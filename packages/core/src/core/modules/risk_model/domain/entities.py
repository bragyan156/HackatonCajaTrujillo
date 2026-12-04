from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from core.modules.risk_model.domain.metrics import CalibrationBin, MetricSet

TARGET_COLUMN = "emergencia_lluvias"
SPLIT_COLUMN = "split"
PERIOD_COLUMN = "periodo"
SPLITS: tuple[str, str, str] = ("train", "valid", "test")
REGION_COLUMNS: dict[str, str] = {
    "region_costa": "costa",
    "region_sierra": "sierra",
    "region_selva_alta": "selva alta",
    "region_selva_baja": "selva baja",
}
NO_REGION = "sin región"

# Kinds of candidate, used for the origin column of the report.
KIND_PAPER = "paper"
KIND_PROPOSED = "propuesto"
KIND_BASELINE = "línea base"


@dataclass(frozen=True, slots=True)
class DatasetSplit:
    """One temporal partition: features ``x`` (rows x features), target, year and region per row."""

    name: str
    x: NDArray[np.float64]
    y: NDArray[np.int64]
    years: NDArray[np.int64]
    regions: tuple[str, ...]

    @property
    def rows(self) -> int:
        return int(self.y.size)

    @property
    def positive_rate(self) -> float:
        return float(self.y.mean()) if self.y.size else 0.0


@dataclass(frozen=True, slots=True)
class ExperimentData:
    dataset_path: str
    features: tuple[str, ...]
    train: DatasetSplit
    valid: DatasetSplit
    test: DatasetSplit

    def column(self, split: DatasetSplit, name: str) -> NDArray[np.float64]:
        return split.x[:, self.features.index(name)]


@dataclass(frozen=True, slots=True)
class CandidateInfo:
    """What a candidate model is and where it comes from."""

    name: str
    label: str
    kind: str
    origin: str
    imbalance: str


@dataclass(frozen=True, slots=True)
class ModelResult:
    info: CandidateInfo
    threshold: float
    train_seconds: float
    tuning_seconds: float
    trials: int
    rows_used: int
    best_params: dict[str, str]
    valid: MetricSet
    test: MetricSet | None = None
    notes: tuple[str, ...] = ()

    @property
    def name(self) -> str:
        return self.info.name


@dataclass(frozen=True, slots=True)
class SelectionDecision:
    winner: str
    reason: str
    ranking: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class FeatureImportance:
    feature: str
    mean_abs_shap: float
    method: str = ""


@dataclass(frozen=True, slots=True)
class SegmentMetrics:
    """Metrics of the winner on a slice of test (a region or a year)."""

    kind: str
    segment: str
    metrics: MetricSet


@dataclass(frozen=True, slots=True)
class ExperimentReport:
    dataset_path: str
    output_dir: str
    created_at: str
    features: tuple[str, ...]
    rows_by_split: dict[str, int]
    positive_rate_by_split: dict[str, float]
    results: tuple[ModelResult, ...]
    selection: SelectionDecision
    shap_top: tuple[FeatureImportance, ...] = ()
    calibration: tuple[CalibrationBin, ...] = ()
    segments: tuple[SegmentMetrics, ...] = ()
    notes: tuple[str, ...] = field(default=())

    def result(self, name: str) -> ModelResult:
        return next(r for r in self.results if r.name == name)

    @property
    def winner(self) -> ModelResult:
        return self.result(self.selection.winner)


@dataclass(frozen=True, slots=True)
class ForecastTrainingSummary:
    """How the forecast model of one horizon was chosen, calibrated and checked.

    ``valid`` and ``test`` are the winner's experiment metrics (its raw score, so ranking metrics
    are the honest ones). ``check`` evaluates the probability on the last test year, calibrated
    only with the earlier test years; the saved model is then recalibrated on all test years.
    """

    horizon: int
    model_name: str
    model_label: str
    data_until: str
    trained_at: str
    features: tuple[str, ...]
    alert_threshold: float
    base_rate: float
    calibration_years: tuple[int, ...]
    valid: MetricSet
    test: MetricSet
    check_year: int
    check: MetricSet
    check_calibration: tuple[CalibrationBin, ...]
    ranking: tuple[str, ...]
    experiment_dir: str
