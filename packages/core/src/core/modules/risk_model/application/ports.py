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
