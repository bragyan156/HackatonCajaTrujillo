from collections.abc import Callable, Sequence

import numpy as np

from core.modules.risk_model.application.ports import (
    CalibratorPort,
    ForecastFeaturesPort,
    ForecastModelStorePort,
)
from core.modules.risk_model.application.services.risk_model_service import (
    Progress,
    RiskModelExperimentService,
)
from core.modules.risk_model.domain.entities import ForecastTrainingSummary
from core.modules.risk_model.domain.forecast import (
    FORECAST_FEATURES,
    DistrictForecast,
    horizon_for,
    risk_level,
)
from core.modules.risk_model.domain.metrics import calibration_bins, compute_metrics
from core.shared.application.ports import ClockPort


def _quiet(_: str) -> None:
    return None


class RiskForecastTrainingService:
    """Trains the forecast model of one horizon and gives it calibrated probabilities.

    1. The experiment compares the candidates (train -> tune on valid -> threshold on valid ->
       test once), exactly like the nowcast experiment, but with forecast features.
    2. Calibration check: Platt scaling fitted on the test years except the last one and
       evaluated on the last one (data the calibration never saw).
    3. The saved model is recalibrated on all test years, the most recent reporting level.
    """

    def __init__(
        self,
        experiment_for: Callable[[int], RiskModelExperimentService],
        features: ForecastFeaturesPort,
        calibrator: CalibratorPort,
        store: ForecastModelStorePort,
        clock: ClockPort,
    ) -> None:
        self._experiment_for = experiment_for
        self._features = features
        self._calibrator = calibrator
        self._store = store
        self._clock = clock

    def train(
        self, horizon: int, progress: Progress = _quiet
    ) -> tuple[ForecastTrainingSummary, list[str]]:
        outcome = self._experiment_for(horizon).run_outcome(progress)
        report, test = outcome.report, outcome.data.test
        winner = report.winner
        if winner.test is None:  # pragma: no cover - the experiment always scores test
            raise RuntimeError("el experimento no evaluó test")

        scores = outcome.winner.predict_score(test.x)
        raw_threshold = np.array([winner.threshold], dtype=np.float64)
        last_year = int(test.years.max())
        earlier = test.years < last_year

        check_map = self._calibrator.fit(scores[earlier], test.y[earlier])
        check_prob = check_map.transform(scores[~earlier])
        check = compute_metrics(
            test.y[~earlier], check_prob, float(check_map.transform(raw_threshold)[0])
        )

        final_map = self._calibrator.fit(scores, test.y)
        summary = ForecastTrainingSummary(
            horizon=horizon,
            model_name=winner.name,
            model_label=winner.info.label,
            data_until=self._features.last_period(),
            trained_at=self._clock.now().isoformat(timespec="seconds"),
            features=outcome.data.features,
            alert_threshold=float(final_map.transform(raw_threshold)[0]),
            base_rate=float(test.y.mean()),
            calibration_years=tuple(sorted({int(y) for y in test.years})),
            valid=winner.valid,
            test=winner.test,
            check_year=last_year,
            check=check,
            check_calibration=tuple(calibration_bins(test.y[~earlier], check_prob)),
            ranking=report.selection.ranking,
            experiment_dir=report.output_dir,
        )
        paths = self._store.save(summary, outcome.winner, final_map)
        for path in paths:
            progress(f"Modelo guardado: {path}")
        return summary, paths


class RiskForecastService:
    """District + future month -> calibrated probability, risk level and alert."""

    def __init__(self, features: ForecastFeaturesPort, store: ForecastModelStorePort) -> None:
        self._features = features
        self._store = store

    def last_known_period(self) -> str:
        return self._features.last_period()

    def predict(
        self, target_period: str, ubigeos: Sequence[str] | None = None
    ) -> list[DistrictForecast]:
        """Forecasts sorted from highest to lowest probability."""
        last = self._features.last_period()
        horizon = horizon_for(last, target_period)
        model = self._store.load(horizon)
        if tuple(model.features) != FORECAST_FEATURES:
            raise RuntimeError("el modelo guardado usa otras variables; vuelve a entrenarlo")
        ids, x = self._features.rows(
            target_period, horizon, list(ubigeos) if ubigeos is not None else None
        )
        if not ids:
            return []
        probabilities = model.probability(x)
        out = [
            DistrictForecast(
                ubigeo=row["ubigeo"],
                departamento=row["departamento"],
                provincia=row["provincia"],
                distrito=row["distrito"],
                target_period=target_period,
                data_until=last,
                horizon=horizon,
                probability=float(p),
                level=risk_level(float(p), model.alert_threshold, model.base_rate),
                alert=bool(p >= model.alert_threshold),
                alert_threshold=model.alert_threshold,
                base_rate=model.base_rate,
            )
            for row, p in zip(ids, probabilities, strict=True)
        ]
        return sorted(out, key=lambda f: f.probability, reverse=True)
