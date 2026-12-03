from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import StrEnum
from typing import Any, Self
from uuid import UUID

from core.shared.domain.errors import ConflictError
from core.shared.domain.run_status import RunStatus


class StepType(StrEnum):
    DEDUPE = "dedupe"
    NULL_STRATEGY = "null_strategy"
    CAST = "cast"
    OUTLIER = "outlier"
    NORMALIZE = "normalize"


@dataclass(frozen=True, slots=True)
class CleaningStep:
    type: StepType
    params: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class CleaningPipeline:
    """A named, ordered list of cleaning steps for one dataset."""

    id: UUID
    name: str
    dataset_id: UUID
    steps: tuple[CleaningStep, ...]
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class QualityReport:
    """Outcome of the data-contract check that runs after cleaning."""

    passed: bool
    rows_before: int
    rows_after: int
    null_counts: Mapping[str, int]
    violations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "rows_before": self.rows_before,
            "rows_after": self.rows_after,
            "null_counts": dict(self.null_counts),
            "violations": list(self.violations),
        }


@dataclass(frozen=True, slots=True)
class CleaningRun:
    id: UUID
    pipeline_id: UUID
    input_version_id: UUID
    output_version_id: UUID | None
    job_id: UUID | None
    status: RunStatus
    quality_report: Mapping[str, Any] | None
    error: str | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    def start(self, now: datetime) -> Self:
        if self.status is not RunStatus.QUEUED:
            raise ConflictError(f"Cannot start a run that is {self.status.value}")
        return replace(self, status=RunStatus.RUNNING, updated_at=now)

    def succeed(
        self, output_version_id: UUID, quality_report: Mapping[str, Any], now: datetime
    ) -> Self:
        if self.status is not RunStatus.RUNNING:
            raise ConflictError(f"Cannot finish a run that is {self.status.value}")
        return replace(
            self,
            status=RunStatus.SUCCEEDED,
            output_version_id=output_version_id,
            quality_report=quality_report,
            updated_at=now,
        )

    def fail(self, error: str, now: datetime) -> Self:
        if self.status in (RunStatus.SUCCEEDED, RunStatus.FAILED):
            raise ConflictError(f"Cannot fail a run that is {self.status.value}")
        return replace(self, status=RunStatus.FAILED, error=error, updated_at=now)
