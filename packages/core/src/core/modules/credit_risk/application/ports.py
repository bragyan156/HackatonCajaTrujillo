from collections.abc import Callable
from typing import Any, Protocol

import numpy as np
from numpy.typing import NDArray

from core.modules.credit_risk.domain.entities import (
    ArrearsSplit,
    ArrearsTrainingData,
    ArrearsTrainingSummary,
    CurrentPortfolio,
    PortfolioSettings,
    PortfolioSummary,
    ProvisionForecastRun,
)

Progress = Callable[[str], None]


class PortfolioGeneratorPort(Protocol):
    """Writes a synthetic portfolio (clients, credits, monthly snapshot) under ``output_dir``."""

    def generate(self, settings: PortfolioSettings, output_dir: str) -> PortfolioSummary: ...


class ArrearsDataPort(Protocol):
    """Builds the rows of the arrears model from a portfolio and the climate forecast."""

    def training_data(self, portfolio_dir: str, progress: Progress) -> ArrearsTrainingData: ...

    def current(
        self,
        portfolio_dir: str,
        months: int,
        progress: Progress,
        category_levels: dict[str, tuple[str, ...]] | None = None,
    ) -> CurrentPortfolio:
        """The credits active in the last month, with feature rows for horizons 1..months
        (categories encoded with the levels the model was trained with)."""
        ...


class ArrearsModelPort(Protocol):
    """A trained arrears model: P(bucket) per row, columns = the 7 buckets."""

    @property
    def name(self) -> str: ...

    @property
    def features(self) -> tuple[str, ...]: ...

    @property
    def category_levels(self) -> dict[str, tuple[str, ...]]: ...

    def predict_proba(self, x: NDArray[np.float64]) -> NDArray[np.float64]: ...


class ArrearsTrainerPort(Protocol):
    """One model family. ``fit`` learns from ``train`` (a part of ``data.train`` or all of
    it); ``data`` gives the feature names, the categorical ones and their levels."""

    @property
    def name(self) -> str: ...

    @property
    def label(self) -> str: ...

    @property
    def params(self) -> dict[str, float | int | str]: ...

    def fit(
        self, data: ArrearsTrainingData, train: ArrearsSplit, progress: Progress
    ) -> ArrearsModelPort: ...


class ArrearsModelStorePort(Protocol):
    def save(self, model: ArrearsModelPort, summary: ArrearsTrainingSummary) -> list[str]: ...

    def load(self) -> ArrearsModelPort: ...


class ForecastWriterPort(Protocol):
    def write(self, run: ProvisionForecastRun, output_dir: str) -> list[str]: ...


class ForecastReaderPort(Protocol):
    """The latest stored provision forecast (raises ``ForecastNotFoundError`` if none)."""

    def latest(self) -> ProvisionForecastRun: ...


class ModelReportPort(Protocol):
    """What the training of each model left: metrics, comparison and importances."""

    def reports(self) -> dict[str, Any]: ...
