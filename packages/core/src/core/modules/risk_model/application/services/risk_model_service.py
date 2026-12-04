from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from core.modules.risk_model.application.ports import (
    CandidateModelPort,
    ExperimentDataPort,
    ExperimentWriterPort,
    ExplainerPort,
    FitOutcome,
    FittedModelPort,
)
from core.modules.risk_model.domain.entities import (
    SPLITS,
    CandidateInfo,
    DatasetSplit,
    ExperimentData,
    ExperimentReport,
    FeatureImportance,
    ModelResult,
    SegmentMetrics,
)
from core.modules.risk_model.domain.errors import NoCandidatesError
from core.modules.risk_model.domain.metrics import (
    best_f1_threshold,
    calibration_bins,
    compute_metrics,
)
from core.modules.risk_model.domain.selection import DEFAULT_TIE_TOLERANCE, select_best
from core.shared.application.ports import ClockPort

Progress = Callable[[str], None]


@dataclass(frozen=True, slots=True)
class ExperimentSettings:
    seed: int = 42
    tie_tolerance: float = DEFAULT_TIE_TOLERANCE
    shap_rows: int = 2000  # 0 turns SHAP off
    shap_top_k: int = 15
    calibration_bins: int = 10


@dataclass(frozen=True, slots=True)
class ExperimentOutcome:
    report: ExperimentReport
    winner: FittedModelPort
    data: ExperimentData


def _quiet(_: str) -> None:
    return None


class RiskModelExperimentService:
    """Compares candidate models on the temporal split and picks the best one.

    Protocol: each candidate trains on train and tunes on valid; the decision threshold of each
    model is the one that maximizes F1 on valid; the winner is chosen on valid (PR-AUC, then F1
    and MCC); only then is test scored, once, with the thresholds fixed.
    """

    def __init__(
        self,
        data: ExperimentDataPort,
        candidates: Sequence[CandidateModelPort],
        explainer: ExplainerPort,
        writer: ExperimentWriterPort,
        clock: ClockPort,
        dataset_path: Path,
        output_root: Path,
        settings: ExperimentSettings | None = None,
    ) -> None:
        self._data = data
        self._candidates = list(candidates)
        self._explainer = explainer
        self._writer = writer
        self._clock = clock
        self._dataset_path = dataset_path
        self._output_root = output_root
        self._settings = settings or ExperimentSettings()

    def run(self, progress: Progress = _quiet) -> ExperimentReport:
        return self.run_outcome(progress).report

    def run_outcome(self, progress: Progress = _quiet) -> ExperimentOutcome:
        """Like ``run`` but also returns the winning model and the data it was judged on."""
        if not self._candidates:
            raise NoCandidatesError()
        data = self._data.load(str(self._dataset_path))
        progress(
            f"Dataset: {data.train.rows:,} train / {data.valid.rows:,} valid / "
            f"{data.test.rows:,} test, {len(data.features)} variables"
        )
        outcomes: dict[str, FitOutcome] = {}
        results: list[ModelResult] = []
        total = len(self._candidates)
        for i, candidate in enumerate(self._candidates, start=1):
            info = candidate.info
            progress(f"[{i}/{total}] {info.label} ...")
            outcome = candidate.fit(data, outcomes)
            outcomes[info.name] = outcome
            result = self._score_valid(info, data.valid, outcome)
            results.append(result)
            progress(
                f"      PR-AUC valid {result.valid.pr_auc:.4f} | F1 {result.valid.f1:.4f} | "
                f"umbral {result.threshold:.4g} | {outcome.train_seconds:.1f} s "
                f"(búsqueda {outcome.tuning_seconds:.1f} s, {outcome.trials} pruebas)"
            )

        decision = select_best(results, self._settings.tie_tolerance)
        progress(f"Ganador en valid: {decision.winner} ({decision.reason})")

        # Test is scored once, after the choice, with every threshold already fixed.
        scored = tuple(self._score_test(r, data.test, outcomes[r.name].model) for r in results)
        winner_model = outcomes[decision.winner].model
        winner = next(r for r in scored if r.name == decision.winner)

        test_scores = winner_model.predict_score(data.test.x)
        calibration = (
            tuple(calibration_bins(data.test.y, test_scores, self._settings.calibration_bins))
            if winner_model.probabilistic
            else ()
        )
        segments = tuple(self._segments(data.test, test_scores, winner))
        shap_top = tuple(self._shap(data, winner_model))

        created = self._clock.now()
        output_dir = self._output_root / created.date().isoformat()
        report = ExperimentReport(
            dataset_path=data.dataset_path,
            output_dir=str(output_dir),
            created_at=created.isoformat(timespec="seconds"),
            features=data.features,
            rows_by_split={s.name: s.rows for s in _splits(data)},
            positive_rate_by_split={s.name: s.positive_rate for s in _splits(data)},
            results=scored,
            selection=decision,
            shap_top=shap_top,
            calibration=calibration,
            segments=segments,
        )
        extra: Mapping[str, object] = {
            "name": winner.name,
            "threshold": winner.threshold,
            "features": list(data.features),
        }
        for path in self._writer.write(report, winner_model, extra):
            progress(f"Escrito: {path}")
        return ExperimentOutcome(report=report, winner=winner_model, data=data)

    @staticmethod
    def _score_valid(info: CandidateInfo, valid: DatasetSplit, outcome: FitOutcome) -> ModelResult:
        scores = outcome.model.predict_score(valid.x)
        threshold = best_f1_threshold(valid.y, scores)
        return ModelResult(
            info=info,
            threshold=threshold,
            train_seconds=outcome.train_seconds,
            tuning_seconds=outcome.tuning_seconds,
            trials=outcome.trials,
            rows_used=outcome.rows_used,
            best_params=outcome.best_params,
            valid=compute_metrics(
                valid.y, scores, threshold, probabilistic=outcome.model.probabilistic
            ),
            notes=outcome.notes,
        )

    @staticmethod
    def _score_test(result: ModelResult, test: DatasetSplit, model: FittedModelPort) -> ModelResult:
        scores = model.predict_score(test.x)
        metrics = compute_metrics(
            test.y, scores, result.threshold, probabilistic=model.probabilistic
        )
        return replace(result, test=metrics)

    @staticmethod
    def _segments(
        test: DatasetSplit, scores: np.ndarray, winner: ModelResult
    ) -> list[SegmentMetrics]:
        out: list[SegmentMetrics] = []
        regions = np.asarray(test.regions)
        prob = winner.test is not None and not np.isnan(winner.test.brier)
        for region in sorted(set(test.regions)):
            mask = regions == region
            out.append(
                SegmentMetrics(
                    "region",
                    region,
                    compute_metrics(
                        test.y[mask], scores[mask], winner.threshold, probabilistic=prob
                    ),
                )
            )
        for year in sorted({int(y) for y in test.years}):
            mask = test.years == year
            out.append(
                SegmentMetrics(
                    "año",
                    str(year),
                    compute_metrics(
                        test.y[mask], scores[mask], winner.threshold, probabilistic=prob
                    ),
                )
            )
        return out

    def _shap(self, data: ExperimentData, model: FittedModelPort) -> list[FeatureImportance]:
        rows = data.test.rows
        n = min(self._settings.shap_rows, rows)
        if n <= 0:  # SHAP turned off
            return []
        rng = np.random.default_rng(self._settings.seed)
        idx = np.sort(rng.choice(rows, size=n, replace=False))
        ranked = self._explainer.importances(model, data.test.x[idx], data.features)
        return sorted(ranked, key=lambda f: f.mean_abs_shap, reverse=True)[
            : self._settings.shap_top_k
        ]


def _splits(data: ExperimentData) -> tuple[DatasetSplit, ...]:
    by_name = {"train": data.train, "valid": data.valid, "test": data.test}
    return tuple(by_name[s] for s in SPLITS)
