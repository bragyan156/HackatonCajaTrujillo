import json
import math
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import polars as pl
import pytest
from numpy.typing import NDArray
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    cohen_kappa_score,
    f1_score,
    jaccard_score,
    log_loss,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)

from core.modules.risk_model import (
    KIND_BASELINE,
    KIND_PAPER,
    CandidateInfo,
    DatasetSplit,
    ExperimentData,
    ExperimentReport,
    ExperimentSettings,
    FeatureImportance,
    FileExperimentWriter,
    FitOutcome,
    FittedModelPort,
    InvalidExperimentDataError,
    InvalidMetricInputError,
    ModelResult,
    NoCandidatesError,
    ParquetExperimentData,
    RiskModelExperimentService,
    default_candidates,
    select_best,
)
from core.modules.risk_model.domain import metrics as m
from core.modules.risk_model.infrastructure.adapters import stratified_subsample
from core.testing import FixedClock

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)


def _cases() -> list[tuple[NDArray[np.int64], NDArray[np.float64]]]:
    rng = np.random.default_rng(0)
    cases = []
    for n, rounding in ((40, None), (60, 1), (200, 2)):
        y = rng.integers(0, 2, n)
        y[:2] = [0, 1]
        s = np.clip(y * 0.3 + rng.random(n) * 0.7, 0, 1)
        if rounding is not None:
            s = np.round(s, rounding)  # ties
        cases.append((y, s))
    return cases


# --- metrics vs sklearn -----------------------------------------------------------------


@pytest.mark.parametrize(("y", "s"), _cases())
def test_ranking_and_probability_metrics_match_sklearn(
    y: NDArray[np.int64], s: NDArray[np.float64]
) -> None:
    assert m.roc_auc(y, s) == pytest.approx(roc_auc_score(y, s))
    assert m.average_precision(y, s) == pytest.approx(average_precision_score(y, s))
    assert m.brier_score(y, s) == pytest.approx(brier_score_loss(y, s))
    assert m.log_loss(y, s) == pytest.approx(log_loss(y, s))


@pytest.mark.parametrize(("y", "s"), _cases())
@pytest.mark.parametrize("threshold", [0.3, 0.5, 0.7])
def test_threshold_metrics_match_sklearn(
    y: NDArray[np.int64], s: NDArray[np.float64], threshold: float
) -> None:
    pred = (s >= threshold).astype(int)
    got = m.compute_metrics(y, s, threshold)
    assert got.accuracy == pytest.approx(accuracy_score(y, pred))
    assert got.balanced_accuracy == pytest.approx(balanced_accuracy_score(y, pred))
    assert got.precision == pytest.approx(precision_score(y, pred, zero_division=0))
    assert got.recall == pytest.approx(recall_score(y, pred))
    assert got.specificity == pytest.approx(recall_score(y, pred, pos_label=0))
    assert got.f1 == pytest.approx(f1_score(y, pred))
    assert got.cohen_kappa == pytest.approx(cohen_kappa_score(y, pred))
    assert got.mcc == pytest.approx(matthews_corrcoef(y, pred))
    assert got.csi == pytest.approx(jaccard_score(y, pred))  # CSI = TP / (TP + FP + FN)
    assert got.threshold == threshold
    assert (got.rows, got.positives) == (y.size, int(y.sum()))


def test_degenerate_cases_do_not_divide_by_zero() -> None:
    y = np.array([0, 0, 1, 1])
    never = m.compute_metrics(y, np.zeros(4), 0.5)
    assert (never.precision, never.recall, never.f1, never.mcc, never.csi) == (0, 0, 0, 0, 0)
    assert never.specificity == 1.0
    one_class = m.compute_metrics(np.zeros(3), np.array([0.1, 0.2, 0.3]), 0.5)
    assert math.isnan(one_class.roc_auc)
    assert math.isnan(one_class.pr_auc)


def test_non_probability_scores_have_no_brier_or_log_loss() -> None:
    got = m.compute_metrics(np.array([0, 1, 1]), np.array([0.5, 2.0, 3.0]), 1.0)
    assert math.isnan(got.brier)
    assert math.isnan(got.log_loss)
    assert got.recall == 1.0
    forced = m.compute_metrics(np.array([0, 1]), np.array([0.2, 0.8]), 0.5, probabilistic=False)
    assert math.isnan(forced.brier)


@pytest.mark.parametrize(("y", "s"), _cases())
def test_best_f1_threshold_is_the_best_distinct_score(
    y: NDArray[np.int64], s: NDArray[np.float64]
) -> None:
    threshold = m.best_f1_threshold(y, s)
    brute = max(f1_score(y, (s >= t).astype(int)) for t in np.unique(s))
    assert threshold in set(np.unique(s))
    assert f1_score(y, (s >= threshold).astype(int)) == pytest.approx(brute)


def test_best_f1_threshold_without_positives_never_alarms() -> None:
    assert m.best_f1_threshold(np.zeros(3), np.array([0.1, 0.5, 0.9])) == math.inf


@pytest.mark.parametrize(("y", "s"), _cases())
def test_calibration_bins_match_sklearn(y: NDArray[np.int64], s: NDArray[np.float64]) -> None:
    observed, predicted = calibration_curve(y, s, n_bins=5, strategy="uniform")
    bins = m.calibration_bins(y, s, n_bins=5)
    assert [b.observed_rate for b in bins] == pytest.approx(list(observed))
    assert [b.mean_predicted for b in bins] == pytest.approx(list(predicted))
    assert sum(b.rows for b in bins) == y.size


@pytest.mark.parametrize(
    ("y", "s"),
    [([0, 1], [0.1]), ([], []), ([0, 2], [0.1, 0.2]), ([0, 1], [0.1, math.nan])],
)
def test_invalid_metric_inputs_are_rejected(y: list[float], s: list[float]) -> None:
    with pytest.raises(InvalidMetricInputError):
        m.roc_auc(y, s)


# --- selection --------------------------------------------------------------------------


def _metrics(pr_auc: float, f1: float = 0.5, mcc: float = 0.4) -> m.MetricSet:
    return m.MetricSet(
        rows=10,
        positives=2,
        roc_auc=0.8,
        pr_auc=pr_auc,
        accuracy=0.9,
        balanced_accuracy=0.7,
        precision=0.5,
        recall=0.5,
        specificity=0.9,
        f1=f1,
        cohen_kappa=0.3,
        mcc=mcc,
        csi=0.3,
        brier=0.1,
        log_loss=0.3,
        threshold=0.5,
    )


def _result(name: str, pr_auc: float, f1: float = 0.5, mcc: float = 0.4) -> ModelResult:
    return ModelResult(
        info=CandidateInfo(name, name, KIND_PAPER, "paper", "none"),
        threshold=0.5,
        train_seconds=1.0,
        tuning_seconds=2.0,
        trials=1,
        rows_used=10,
        best_params={},
        valid=_metrics(pr_auc, f1, mcc),
    )


def test_selection_picks_the_best_valid_pr_auc_not_accuracy() -> None:
    decision = select_best([_result("a", 0.30), _result("b", 0.45), _result("c", 0.40)])
    assert decision.winner == "b"
    assert decision.ranking == ("b", "c", "a")
    assert "PR-AUC" in decision.reason


def test_selection_breaks_pr_auc_ties_with_f1_then_mcc() -> None:
    results = [
        _result("a", 0.4500, f1=0.50, mcc=0.40),
        _result("b", 0.4495, f1=0.55, mcc=0.30),
        _result("c", 0.4495, f1=0.55, mcc=0.35),
        _result("d", 0.4000, f1=0.90, mcc=0.90),
    ]
    decision = select_best(results, tie_tolerance=0.001)
    assert decision.winner == "c"
    assert "empate" in decision.reason
    assert decision.ranking[0] == "c"
    assert select_best(results, tie_tolerance=0.0).winner == "a"


def test_selection_ignores_nan_and_needs_candidates() -> None:
    assert select_best([_result("nan", math.nan), _result("ok", 0.1)]).winner == "ok"
    with pytest.raises(NoCandidatesError):
        select_best([])


# --- service with fakes -----------------------------------------------------------------

FEATURES = ("lluvia_mm", "emerg_lag1", "emerg_hist_tasa", "lluvia_ratio_clim", "ruido")


def _split(name: str, n: int, seed: int, year: int) -> DatasetSplit:
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.2).astype(np.int64)
    rain = y * 1.0 + rng.random(n)
    x = np.column_stack(
        [rain, y * (rng.random(n) < 0.5), rng.random(n) * 0.3, rain * 2, rng.random(n)]
    ).astype(np.float64)
    regions = tuple("costa" if i % 2 else "sierra" for i in range(n))
    years = np.full(n, year, dtype=np.int64)
    years[: n // 2] = year + 1
    return DatasetSplit(name=name, x=x, y=y, years=years, regions=regions)


def _data() -> ExperimentData:
    return ExperimentData(
        dataset_path="synthetic.parquet",
        features=FEATURES,
        train=_split("train", 300, 1, 2010),
        valid=_split("valid", 120, 2, 2020),
        test=_split("test", 120, 3, 2023),
    )


class FakeScorer:
    def __init__(self, column: int, log: list[str], name: str) -> None:
        self.column = column
        self.log = log
        self.name = name
        self.probabilistic = True

    def predict_score(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        self.log.append(f"score:{self.name}:{x.shape[0]}")
        return np.clip(x[:, self.column] / 2.0, 0.0, 1.0)

    def artifact(self) -> object:
        return {"fake": self.name}


class FakeCandidate:
    def __init__(self, name: str, column: int, log: list[str]) -> None:
        self.info = CandidateInfo(name, name.upper(), KIND_BASELINE, "fake", "none")
        self._column = column
        self._log = log
        self.seen: list[str] = []

    def fit(self, data: ExperimentData, fitted: Mapping[str, FitOutcome]) -> FitOutcome:
        self._log.append(f"fit:{self.info.name}")
        self.seen = list(fitted)
        return FitOutcome(
            model=FakeScorer(self._column, self._log, self.info.name),
            best_params={"col": str(self._column)},
            train_seconds=0.5,
            tuning_seconds=1.5,
            trials=3,
            rows_used=data.train.rows,
            notes=("nota",),
        )


class FakeData:
    def __init__(self, data: ExperimentData) -> None:
        self.data = data
        self.paths: list[str] = []

    def load(self, dataset_path: str) -> ExperimentData:
        self.paths.append(dataset_path)
        return self.data


class FakeExplainer:
    def __init__(self) -> None:
        self.rows: list[int] = []

    def importances(
        self, model: FittedModelPort, x: NDArray[np.float64], features: Sequence[str]
    ) -> list[FeatureImportance]:
        self.rows.append(x.shape[0])
        return [FeatureImportance(f, float(i)) for i, f in enumerate(features)]


class FakeWriter:
    def __init__(self) -> None:
        self.calls: list[tuple[ExperimentReport, object, dict[str, object]]] = []

    def write(
        self, report: ExperimentReport, best_model: FittedModelPort, extra: Mapping[str, object]
    ) -> list[str]:
        self.calls.append((report, best_model.artifact(), dict(extra)))
        return ["results.csv"]


def _service(
    candidates: list[FakeCandidate], tmp_path: Path
) -> tuple[RiskModelExperimentService, FakeData, FakeExplainer, FakeWriter]:
    data, explainer, writer = FakeData(_data()), FakeExplainer(), FakeWriter()
    service = RiskModelExperimentService(
        data=data,
        candidates=candidates,
        explainer=explainer,
        writer=writer,
        clock=FixedClock(NOW),
        dataset_path=tmp_path / "dataset.parquet",
        output_root=tmp_path / "experiments",
        settings=ExperimentSettings(shap_rows=50, shap_top_k=3, calibration_bins=5),
    )
    return service, data, explainer, writer


def test_service_compares_candidates_and_scores_test_once_after_choosing(
    tmp_path: Path,
) -> None:
    log: list[str] = []
    good, noise = FakeCandidate("good", 0, log), FakeCandidate("noise", 4, log)
    service, data, explainer, writer = _service([noise, good], tmp_path)
    progress: list[str] = []

    report = service.run(progress.append)

    assert data.paths == [str(tmp_path / "dataset.parquet")]
    assert good.seen == ["noise"]  # later candidates see earlier outcomes (stacking)
    assert report.selection.winner == "good"
    # every fit and valid score happens before any test score (120 valid rows vs test)
    first_test = log.index("score:noise:120", log.index("fit:good"))
    assert all(not e.startswith("fit:") for e in log[first_test:])
    # thresholds come from valid and are reused on test unchanged
    v = _data().valid
    for r in report.results:
        col = 0 if r.name == "good" else 4
        scores = np.clip(v.x[:, col] / 2, 0, 1)
        assert r.threshold == m.best_f1_threshold(v.y, scores)
        assert r.test is not None
        assert r.test.threshold == r.threshold
        assert r.valid == m.compute_metrics(v.y, scores, r.threshold)
        assert (r.train_seconds, r.tuning_seconds, r.trials, r.notes) == (0.5, 1.5, 3, ("nota",))
    t = _data().test
    winner = report.winner
    assert winner.test == m.compute_metrics(t.y, np.clip(t.x[:, 0] / 2, 0, 1), winner.threshold)
    # winner extras: shap on a test subsample, calibration, region and year segments
    assert explainer.rows == [50]
    assert [f.feature for f in report.shap_top] == ["ruido", "lluvia_ratio_clim", "emerg_hist_tasa"]
    assert sum(b.rows for b in report.calibration) == t.rows
    assert {(s.kind, s.segment) for s in report.segments} == {
        ("region", "costa"),
        ("region", "sierra"),
        ("año", "2023"),
        ("año", "2024"),
    }
    assert report.output_dir == str(tmp_path / "experiments" / "2026-12-03")
    assert report.rows_by_split == {"train": 300, "valid": 120, "test": 120}
    assert len(writer.calls) == 1
    _, artifact, extra = writer.calls[0]
    assert artifact == {"fake": "good"}
    assert extra == {"name": "good", "threshold": winner.threshold, "features": list(FEATURES)}
    assert any("Ganador" in p for p in progress)


def test_shap_rows_zero_turns_shap_off(tmp_path: Path) -> None:
    log: list[str] = []
    service, _, explainer, _ = _service([FakeCandidate("good", 0, log)], tmp_path)
    service._settings = ExperimentSettings(shap_rows=0)
    report = service.run()
    assert explainer.rows == []
    assert report.shap_top == ()
    assert report.calibration  # the rest of the winner analysis still runs


def test_service_without_candidates_fails(tmp_path: Path) -> None:
    service, *_ = _service([], tmp_path)
    with pytest.raises(NoCandidatesError):
        service.run()


# --- adapters on tiny synthetic data ----------------------------------------------------


def _write_dataset(tmp_path: Path, features: Sequence[str] = FEATURES) -> Path:
    rows = []
    for split, year in (("train", 2010), ("valid", 2020), ("test", 2023)):
        s = _split(split, 40, year, year)
        for i in range(s.rows):
            row = {f: float(s.x[i, j]) for j, f in enumerate(FEATURES)}
            row |= {
                "ubigeo": f"{i:06d}",
                "periodo": f"{s.years[i]}-01",
                "split": split,
                "emergencia_lluvias": int(s.y[i]),
                "region_costa": float(i % 2),
                "region_sierra": float(1 - i % 2) if i != 0 else 0.0,
                "region_selva_alta": 0.0,
                "region_selva_baja": 0.0,
            }
            rows.append(row)
    path = tmp_path / "dataset.parquet"
    pl.DataFrame(rows).write_parquet(path)
    (tmp_path / "features.json").write_text(
        json.dumps({"features": {f: f for f in features}}), encoding="utf-8"
    )
    return path


def test_parquet_loader_uses_features_json_and_the_split_column(tmp_path: Path) -> None:
    path = _write_dataset(tmp_path, features=("lluvia_mm", "ruido"))
    data = ParquetExperimentData().load(str(path))
    assert data.features == ("lluvia_mm", "ruido")
    assert data.train.x.shape == (40, 2)
    assert set(data.valid.years.tolist()) == {2020, 2021}
    assert data.test.regions[:3] == ("sin región", "costa", "sierra")


def test_parquet_loader_rejects_missing_columns(tmp_path: Path) -> None:
    path = _write_dataset(tmp_path, features=("lluvia_mm", "no_existe"))
    with pytest.raises(InvalidExperimentDataError, match="no_existe"):
        ParquetExperimentData().load(str(path))


def test_stratified_subsample_keeps_the_positive_rate() -> None:
    y = np.array([1] * 100 + [0] * 900)
    idx = stratified_subsample(y, 200)
    assert idx.size == 200
    assert int(y[idx].sum()) == 20
    assert stratified_subsample(y[:50], 200).size == 50


def test_default_candidates_cover_papers_proposed_and_baselines() -> None:
    names = [c.info.name for c in default_candidates()]
    assert names == [
        "random_forest",
        "xgboost",
        "lightgbm",
        "stacking",
        "maxent",
        "catboost",
        "balanced_random_forest",
        "hist_gradient_boosting",
        "logistic_regression",
        "knn",
        "persistencia",
        "climatologia",
        "regla_lluvia",
    ]
    only = [c.info.name for c in default_candidates(only=["stacking"])]
    assert only == ["random_forest", "xgboost", "lightgbm", "stacking"]
    with pytest.raises(ValueError, match="nope"):
        default_candidates(only=["nope"])


def test_cheap_real_candidates_and_writer_end_to_end(tmp_path: Path) -> None:
    path = _write_dataset(tmp_path)
    candidates = default_candidates(
        max_trials=1,
        only=["logistic_regression", "knn", "persistencia", "climatologia", "regla_lluvia"],
    )
    service = RiskModelExperimentService(
        data=ParquetExperimentData(),
        candidates=candidates,
        explainer=FakeExplainer(),
        writer=FileExperimentWriter(),
        clock=FixedClock(NOW),
        dataset_path=path,
        output_root=tmp_path / "out",
    )
    report = service.run()
    out = tmp_path / "out" / "2026-12-03"
    for name in ("results.csv", "results.md", "best_model.joblib", "shap_top15.csv"):
        assert (out / name).is_file()
    csv_rows = pl.read_csv(out / "results.csv")
    assert csv_rows.height == 2 * len(candidates)
    assert set(csv_rows["particion"].to_list()) == {"valid", "test"}
    rule = report.result("regla_lluvia")
    assert math.isnan(rule.valid.brier)  # a ratio is not a probability
    saved = joblib.load(out / "best_model.joblib")
    assert saved["name"] == report.selection.winner
    assert saved["features"] == list(FEATURES)
    md = (out / "results.md").read_text(encoding="utf-8")
    assert "Modelo ganador" in md
