"""Risk model module: compare candidate classifiers on the district x month risk dataset.

Trains on train, tunes and picks thresholds on valid, scores test once. Public API only.
"""

from core.modules.risk_model.application.ports import (
    CandidateModelPort,
    ExperimentDataPort,
    ExperimentWriterPort,
    ExplainerPort,
    FitOutcome,
    FittedModelPort,
)
from core.modules.risk_model.application.services import (
    ExperimentSettings,
    RiskModelExperimentService,
)
from core.modules.risk_model.domain.entities import (
    KIND_BASELINE,
    KIND_PAPER,
    KIND_PROPOSED,
    CandidateInfo,
    DatasetSplit,
    ExperimentData,
    ExperimentReport,
    FeatureImportance,
    ModelResult,
    SegmentMetrics,
    SelectionDecision,
)
from core.modules.risk_model.domain.errors import (
    DatasetNotFoundError,
    InvalidExperimentDataError,
    InvalidMetricInputError,
    NoCandidatesError,
)
from core.modules.risk_model.domain.metrics import MetricSet, compute_metrics
from core.modules.risk_model.domain.selection import select_best
from core.modules.risk_model.infrastructure.adapters import (
    FileExperimentWriter,
    ParquetExperimentData,
    ShapExplainer,
    candidate_names,
    default_candidates,
)

__all__ = [
    "KIND_BASELINE",
    "KIND_PAPER",
    "KIND_PROPOSED",
    "CandidateInfo",
    "CandidateModelPort",
    "DatasetNotFoundError",
    "DatasetSplit",
    "ExperimentData",
    "ExperimentDataPort",
    "ExperimentReport",
    "ExperimentSettings",
    "ExperimentWriterPort",
    "ExplainerPort",
    "FeatureImportance",
    "FileExperimentWriter",
    "FitOutcome",
    "FittedModelPort",
    "InvalidExperimentDataError",
    "InvalidMetricInputError",
    "MetricSet",
    "ModelResult",
    "NoCandidatesError",
    "ParquetExperimentData",
    "RiskModelExperimentService",
    "SegmentMetrics",
    "SelectionDecision",
    "ShapExplainer",
    "candidate_names",
    "compute_metrics",
    "default_candidates",
    "select_best",
]
