"""Cleaning module: declarative pipelines and the data-contract check.

Public API only; ORM models are never exported.
"""

from core.modules.cleaning.application.ports import (
    CleaningEnginePort,
    CleaningOutcome,
    CleaningRunRepositoryPort,
    CleaningStepPort,
    PipelineRepositoryPort,
)
from core.modules.cleaning.application.services import (
    CleaningService,
)
from core.modules.cleaning.domain.entities import (
    CleaningPipeline,
    CleaningRun,
    CleaningStep,
    QualityReport,
    StepType,
)
from core.modules.cleaning.domain.errors import (
    CleaningRunNotFoundError,
    DuplicatePipelineError,
    InvalidCleaningStepError,
    PipelineNotFoundError,
)
from core.modules.cleaning.infrastructure.adapters import (
    PolarsCleaningEngine,
    default_steps,
)
from core.modules.cleaning.infrastructure.persistence.sqlalchemy import (
    SqlAlchemyCleaningRunRepository,
    SqlAlchemyPipelineRepository,
)

__all__ = [
    "CleaningEnginePort",
    "CleaningOutcome",
    "CleaningPipeline",
    "CleaningRun",
    "CleaningRunNotFoundError",
    "CleaningRunRepositoryPort",
    "CleaningService",
    "CleaningStep",
    "CleaningStepPort",
    "DuplicatePipelineError",
    "InvalidCleaningStepError",
    "PipelineNotFoundError",
    "PipelineRepositoryPort",
    "PolarsCleaningEngine",
    "QualityReport",
    "SqlAlchemyCleaningRunRepository",
    "SqlAlchemyPipelineRepository",
    "StepType",
    "default_steps",
]
