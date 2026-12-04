"""Probability calibration (Platt scaling) and the saved forecast model per horizon."""

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from numpy.typing import NDArray

from core.modules.risk_model.application.ports import FittedModelPort
from core.modules.risk_model.domain.entities import ForecastTrainingSummary

EPS = 1e-6


def _logit(p: NDArray[np.float64]) -> NDArray[np.float64]:
    q = np.clip(np.asarray(p, dtype=np.float64), EPS, 1 - EPS)
    return np.asarray(np.log(q / (1 - q)), dtype=np.float64)


@dataclass(frozen=True, slots=True)
class PlattMap:
    """p = 1 / (1 + exp(-(a * logit(score) + b))). Monotone: keeps the ranking of the scores."""

    a: float
    b: float

    def transform(self, scores: NDArray[np.float64]) -> NDArray[np.float64]:
        z = self.a * _logit(scores) + self.b
        return np.asarray(1.0 / (1.0 + np.exp(-z)), dtype=np.float64)


class PlattCalibrator:
    """Fits the two Platt parameters with an (almost) unpenalized logistic regression."""

    def fit(self, scores: NDArray[np.float64], y: NDArray[np.int64]) -> PlattMap:
        from sklearn.linear_model import LogisticRegression

        model = LogisticRegression(C=1e6, max_iter=1000)
        model.fit(_logit(scores).reshape(-1, 1), np.asarray(y))
        return PlattMap(a=float(model.coef_[0, 0]), b=float(model.intercept_[0]))


@dataclass(slots=True)
class CalibratedForecastModel:
    """What is saved per horizon: the ranker, its calibration and the decision rule."""

    horizon: int
    name: str
    features: tuple[str, ...]
    estimator: Any
    calibration: PlattMap
    alert_threshold: float
    base_rate: float
    data_until: str
    summary: dict[str, Any] = field(default_factory=dict)

    def probability(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        raw = np.asarray(self.estimator.predict_proba(x), dtype=np.float64)
        scores = raw[:, 1] if raw.ndim == 2 else raw.ravel()
        return self.calibration.transform(scores)


def _clean(value: Any) -> Any:
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_clean(v) for v in value]
    return value


class JoblibForecastModelStore:
    """``<root>/h<N>.joblib`` (the model) and ``<root>/h<N>.json`` (its summary)."""

    def __init__(self, root: Path) -> None:
        self._root = root

    def path(self, horizon: int) -> Path:
        return self._root / f"h{horizon}.joblib"

    def save(
        self, summary: ForecastTrainingSummary, model: FittedModelPort, calibration: Any
    ) -> list[str]:
        if not isinstance(calibration, PlattMap):
            raise TypeError("se esperaba una calibración PlattMap")
        self._root.mkdir(parents=True, exist_ok=True)
        info = _clean(asdict(summary))
        artifact = CalibratedForecastModel(
            horizon=summary.horizon,
            name=summary.model_name,
            features=summary.features,
            estimator=model.artifact(),
            calibration=calibration,
            alert_threshold=summary.alert_threshold,
            base_rate=summary.base_rate,
            data_until=summary.data_until,
            summary=info,
        )
        model_path = self.path(summary.horizon)
        joblib.dump(artifact, model_path)
        json_path = model_path.with_suffix(".json")
        json_path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        return [str(model_path), str(json_path)]

    def load(self, horizon: int) -> CalibratedForecastModel:
        path = self.path(horizon)
        if not path.is_file():
            raise FileNotFoundError(
                f"no hay modelo de pronóstico a {horizon} meses en {path}; "
                "entrénalo con `pnpm model:train-forecast`"
            )
        artifact = joblib.load(path)
        if not isinstance(artifact, CalibratedForecastModel):
            raise TypeError(f"{path} no es un modelo de pronóstico")
        return artifact
