import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from core.modules.credit_risk.application.ports import (
    ArrearsDataPort,
    ArrearsModelPort,
    ArrearsModelStorePort,
    ArrearsTrainerPort,
    ForecastWriterPort,
    PortfolioGeneratorPort,
    Progress,
)
from core.modules.credit_risk.domain.entities import (
    ArrearsSplit,
    ArrearsTrainingSummary,
    CandidateResult,
    PortfolioSettings,
    PortfolioSummary,
    ProvisionForecastRun,
)
from core.modules.credit_risk.domain.errors import InvalidWindowError
from core.modules.credit_risk.domain.features import ARREARS_FEATURES, FEATURE_GROUPS, MAX_WINDOW
from core.modules.credit_risk.domain.forecast import build_forecast
from core.modules.credit_risk.domain.metrics import (
    TransitionBaseline,
    arrears_metrics,
    bucket_category_matrix,
    permutation_importances,
    split_validation,
    subset,
)
from core.modules.credit_risk.domain.sbs import (
    DEFAULT_POLICY,
    N_BUCKETS,
    ProvisionPolicy,
    RiskCategory,
)
from core.modules.risk_model.domain.forecast import add_months
from core.shared.application.ports import ClockPort

IMPORTANCE_ROWS = 40_000
VALID_MONTHS = 12
SEED = 42


def _quiet(_: str) -> None:
    return None


class PortfolioService:
    """Generates the synthetic portfolio into ``<output_root>/<YYYY-MM-DD>/``."""

    def __init__(self, generator: PortfolioGeneratorPort, clock: ClockPort, output_root: Path):
        self._generator = generator
        self._clock = clock
        self._output_root = output_root

    def generate(self, settings: PortfolioSettings) -> PortfolioSummary:
        output_dir = self._output_root / self._clock.now().date().isoformat()
        return self._generator.generate(settings, str(output_dir))


def climate_sensitivity_by_rubro(
    model: ArrearsModelPort, split: ArrearsSplit, *, rows: int = 20_000, seed: int = SEED
) -> dict[str, float]:
    """What the model learned about each activity: mean P(worse than Normal) of today's Normal
    credits when their district is forecast in alert, minus the same with a calm forecast.

    Everything else about each credit stays as it is, so the gap is the climate effect.
    """
    features = model.features
    current_cat = bucket_category_matrix(split.credit_type)[
        np.arange(split.rows), split.current_bucket
    ]
    candidates = np.flatnonzero(current_cat == int(RiskCategory.NORMAL))
    if candidates.size == 0:
        return {}
    rng = np.random.default_rng(seed)
    pick = rng.choice(candidates, size=min(rows, candidates.size), replace=False)
    sample = subset(split, np.isin(np.arange(split.rows), pick))
    horizon = sample.x[:, features.index("horizonte")]

    def scenario(prob: float, any_prob: float, alert: bool) -> NDArray[np.float64]:
        x = sample.x.copy()
        x[:, features.index("clima_prob_mes")] = prob
        x[:, features.index("clima_prob_max_ventana")] = prob
        x[:, features.index("clima_prob_alguna_ventana")] = any_prob
        x[:, features.index("clima_meses_alerta_ventana")] = horizon if alert else 0.0
        proba = model.predict_proba(x)
        worse = bucket_category_matrix(sample.credit_type) > int(RiskCategory.NORMAL)
        return np.asarray((proba * worse).sum(axis=1), dtype=np.float64)

    gap = scenario(0.85, 0.95, alert=True) - scenario(0.02, 0.05, alert=False)
    rubros = np.array(sample.rubro)
    out = {str(r): float(gap[rubros == r].mean()) for r in np.unique(rubros)}
    return dict(sorted(out.items(), key=lambda kv: kv[1], reverse=True))


class ArrearsTrainingService:
    """Compares several model families and keeps the best one.

    Every candidate learns from the train months whose outcome is known before
    ``valid_from`` (the last train year) and is scored on the credits issued from then on; the
    lowest log loss there wins, is refitted on the whole train period and is scored once on the
    test months. A transition-matrix baseline (where each credit is today and how credits
    usually move) is the reference every candidate must beat.
    """

    def __init__(
        self,
        data: ArrearsDataPort,
        trainers: Sequence[ArrearsTrainerPort],
        store: ArrearsModelStorePort,
        clock: ClockPort,
        *,
        valid_months: int = VALID_MONTHS,
    ) -> None:
        if not trainers:
            raise ValueError("se necesita al menos un modelo candidato")
        self._data = data
        self._trainers = list(trainers)
        self._store = store
        self._clock = clock
        self._valid_months = valid_months

    def train(
        self, portfolio_dir: str, progress: Progress = _quiet
    ) -> tuple[ArrearsTrainingSummary, list[str]]:
        data = self._data.training_data(portfolio_dir, progress)
        test = data.test
        valid_from = add_months(data.test_from, -self._valid_months)
        fit, valid = split_validation(data.train, valid_from)
        progress(
            f"Filas: {fit.rows:,} para ajustar (objetivo antes de {valid_from}) / "
            f"{valid.rows:,} validación (emitidas {valid_from} a {data.train_until}) / "
            f"{test.rows:,} prueba (desde {data.test_from})"
        )
        baseline_valid = arrears_metrics(valid, TransitionBaseline(fit).predict_proba(valid))
        candidates = []
        for i, trainer in enumerate(self._trainers, start=1):
            progress(f"[{i}/{len(self._trainers)}] {trainer.label} ...")
            started = time.perf_counter()
            candidate = trainer.fit(data, fit, progress)
            seconds = time.perf_counter() - started
            result = CandidateResult(
                name=trainer.name,
                label=trainer.label,
                valid=arrears_metrics(valid, candidate.predict_proba(valid.x)),
                test=arrears_metrics(test, candidate.predict_proba(test.x)),
                fit_seconds=round(seconds, 1),
                params=trainer.params,
            )
            candidates.append(result)
            progress(
                f"      log loss valid {result.valid.log_loss:.4f} "
                f"(línea base {baseline_valid.log_loss:.4f}) | AUC deterioro "
                f"{result.valid.deterioration_auc:.3f} | {seconds:.0f} s"
            )
        best = min(candidates, key=lambda c: c.valid.log_loss)
        winner = next(t for t in self._trainers if t.name == best.name)
        progress(f"Ganador en validación: {best.label}. Reentrenando con todo el periodo ...")
        model = winner.fit(data, data.train, progress)

        proba = model.predict_proba(test.x)
        base_proba = TransitionBaseline(data.train).predict_proba(test)
        by_horizon = {}
        by_horizon_baseline = {}
        for h in range(1, MAX_WINDOW + 1):
            mask = test.horizon == h
            if mask.any():
                by_horizon[h] = arrears_metrics(subset(test, mask), proba[mask])
                by_horizon_baseline[h] = arrears_metrics(subset(test, mask), base_proba[mask])
        progress("Midiendo la importancia de cada variable y grupo de variables ...")
        importance_split = test
        if test.rows > IMPORTANCE_ROWS:
            rng = np.random.default_rng(SEED)
            keep = np.zeros(test.rows, dtype=bool)
            keep[rng.choice(test.rows, size=IMPORTANCE_ROWS, replace=False)] = True
            importance_split = subset(test, keep)
        groups = permutation_importances(
            model.predict_proba, model.features, importance_split, FEATURE_GROUPS, SEED
        )
        singles = permutation_importances(
            model.predict_proba,
            model.features,
            importance_split,
            {name: (name,) for name in model.features},
            SEED,
        )
        summary = ArrearsTrainingSummary(
            trained_at=self._clock.now().isoformat(timespec="seconds"),
            portfolio_dir=portfolio_dir,
            data_until=data.data_until,
            train_until=data.train_until,
            test_from=data.test_from,
            train_rows=data.train.rows,
            test_rows=test.rows,
            model_name=model.name,
            features=model.features,
            model=arrears_metrics(test, proba),
            baseline=arrears_metrics(test, base_proba),
            by_horizon=by_horizon,
            importances=tuple(sorted(groups, key=lambda g: -g.log_loss_increase)),
            rubro_effect=climate_sensitivity_by_rubro(model, test),
            valid_from=valid_from,
            valid_rows=valid.rows,
            candidates=tuple(candidates),
            baseline_valid=baseline_valid,
            feature_importances={
                g.group: g.log_loss_increase
                for g in sorted(singles, key=lambda g: -g.log_loss_increase)
            },
            by_horizon_baseline=by_horizon_baseline,
        )
        paths = self._store.save(model, summary)
        return summary, paths


class ProvisionForecastService:
    """Next 1..N months: districts and their climate state, affected clients and the expected
    provision expense. Computes every window up to ``max_months`` at once (the map only reads
    the stored result) and writes it under ``<output_root>/<last data month>/``."""

    def __init__(
        self,
        data: ArrearsDataPort,
        store: ArrearsModelStorePort,
        writer: ForecastWriterPort,
        clock: ClockPort,
        output_root: Path,
        policy: ProvisionPolicy = DEFAULT_POLICY,
    ) -> None:
        self._data = data
        self._store = store
        self._writer = writer
        self._clock = clock
        self._output_root = output_root
        self._policy = policy

    def forecast(
        self, portfolio_dir: str, max_months: int = MAX_WINDOW, progress: Progress = _quiet
    ) -> ProvisionForecastRun:
        if not 1 <= max_months <= MAX_WINDOW:
            raise InvalidWindowError(max_months, MAX_WINDOW)
        model = self._store.load()
        if tuple(model.features) != ARREARS_FEATURES:
            raise RuntimeError("el modelo de atraso usa otras variables; vuelve a entrenarlo")
        current = self._data.current(portfolio_dir, max_months, progress, model.category_levels)
        progress(f"Pronosticando {len(current.credits):,} créditos a 1..{max_months} meses ...")
        probabilities: dict[int, NDArray[np.float64]] = {}
        for h in range(1, max_months + 1):
            proba = model.predict_proba(current.features[h])
            if proba.shape[1] != N_BUCKETS:
                raise RuntimeError("el modelo de atraso no devuelve los 7 tramos")
            probabilities[h] = proba
        run = build_forecast(
            current,
            probabilities,
            generated_at=self._clock.now().isoformat(timespec="seconds"),
            policy=self._policy,
        )
        output_dir = str(self._output_root / current.data_until)
        files = self._writer.write(run, output_dir)
        return ProvisionForecastRun(
            data_until=run.data_until,
            generated_at=run.generated_at,
            max_months=run.max_months,
            zone_months=run.zone_months,
            zones=run.zones,
            credits=run.credits,
            totals=run.totals,
            output_dir=output_dir,
            files=tuple(files),
        )
