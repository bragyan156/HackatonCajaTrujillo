from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from core.modules.risk_model.domain.entities import (
    CandidateInfo,
    ExperimentData,
    ExperimentReport,
    FeatureImportance,
    ForecastTrainingSummary,
)


class FittedModelPort(Protocol):
    """A trained model (or baseline rule) that scores rows; higher score = more risk."""

    @property
    def probabilistic(self) -> bool:
        """True when scores are probabilities in [0, 1] (Brier and log loss make sense)."""
        ...

    def predict_score(self, x: NDArray[np.float64]) -> NDArray[np.float64]: ...

    def artifact(self) -> object:
        """The object to persist (estimator, pipeline or rule)."""
        ...


@dataclass(frozen=True, slots=True)
class FitOutcome:
    model: FittedModelPort
    best_params: dict[str, str]
    train_seconds: float
    tuning_seconds: float
    trials: int
    rows_used: int
    notes: tuple[str, ...] = field(default=())


class CandidateModelPort(Protocol):
    """Trains on ``data.train`` and tunes hyperparameters on ``data.valid`` (never on test).

    ``fitted`` holds the outcomes of the candidates that ran before (stacking reuses them).
    """

    @property
    def info(self) -> CandidateInfo: ...

    def fit(self, data: ExperimentData, fitted: Mapping[str, FitOutcome]) -> FitOutcome: ...


class ExperimentDataPort(Protocol):
    def load(self, dataset_path: str) -> ExperimentData: ...


class ExplainerPort(Protocol):
    """Mean |SHAP| per feature of ``model`` on the rows ``x``, highest first."""

    def importances(
        self, model: FittedModelPort, x: NDArray[np.float64], features: Sequence[str]
    ) -> list[FeatureImportance]: ...


class ExperimentWriterPort(Protocol):
    """Persists the report files and the winning model; returns the paths written."""

    def write(
        self, report: ExperimentReport, best_model: FittedModelPort, extra: Mapping[str, object]
    ) -> list[str]: ...


class ProbabilityMapPort(Protocol):
    """Monotone map from a model score to a calibrated probability."""

    def transform(self, scores: NDArray[np.float64]) -> NDArray[np.float64]: ...


class CalibratorPort(Protocol):
    def fit(self, scores: NDArray[np.float64], y: NDArray[np.int64]) -> ProbabilityMapPort: ...


class ForecastModelPort(Protocol):
    """A saved forecast model: calibrated probability plus its decision rule."""

    horizon: int
    name: str
    features: tuple[str, ...]
    alert_threshold: float
    base_rate: float
    data_until: str

    def probability(self, x: NDArray[np.float64]) -> NDArray[np.float64]: ...


class ForecastModelStorePort(Protocol):
    def save(
        self, summary: ForecastTrainingSummary, model: FittedModelPort, calibration: object
    ) -> list[str]: ...

    def load(self, horizon: int) -> ForecastModelPort: ...


class ForecastFeaturesPort(Protocol):
    """Feature rows of a target month, built only from data known ``horizon`` months before."""

    def last_period(self) -> str: ...

    def rows(
        self, target_period: str, horizon: int, ubigeos: list[str] | None = None
    ) -> tuple[list[dict[str, str]], NDArray[np.float64]]: ...
