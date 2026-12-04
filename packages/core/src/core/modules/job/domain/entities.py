from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from typing import Any, Self
from uuid import UUID

from core.modules.job.domain.errors import InvalidJobTransitionError
from core.shared.domain.errors import ValidationError


class JobType(StrEnum):
    EXTRACTION = "extraction"
    CLEANING = "cleaning"
    TRAINING = "training"
    BATCH_INFERENCE = "batch_inference"
    IMAGE_EXTRACTION = "image_extraction"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class Job:
    """Tracked background work. Transitions: queued -> running -> succeeded | failed."""

    id: UUID
    type: JobType
    status: JobStatus
    progress: int
    logs: tuple[str, ...]
    error: str | None
    payload: Mapping[str, Any]
    result: Mapping[str, Any] | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def queued(
        cls,
        *,
        job_id: UUID,
        job_type: JobType,
        payload: Mapping[str, Any],
        created_by: UUID | None,
        now: datetime,
    ) -> Self:
        return cls(
            id=job_id,
            type=job_type,
            status=JobStatus.QUEUED,
            progress=0,
            logs=(),
            error=None,
            payload=payload,
            result=None,
            created_by=created_by,
            created_at=now,
            updated_at=now,
        )

    def start(self, now: datetime) -> Self:
        self._require(JobStatus.QUEUED, "start")
        return replace(self, status=JobStatus.RUNNING, updated_at=now)

    def with_progress(self, progress: int, now: datetime, log: str | None = None) -> Self:
        self._require(JobStatus.RUNNING, "report progress on")
        if not 0 <= progress <= 100:
            raise ValidationError("Progress must be between 0 and 100")
        logs = (*self.logs, log) if log else self.logs
        return replace(self, progress=progress, logs=logs, updated_at=now)

    def succeed(self, result: Mapping[str, Any] | None, now: datetime) -> Self:
        self._require(JobStatus.RUNNING, "finish")
        return replace(
            self, status=JobStatus.SUCCEEDED, progress=100, result=result, updated_at=now
        )

    def fail(self, error: str, now: datetime) -> Self:
        if self.status not in (JobStatus.QUEUED, JobStatus.RUNNING):
            raise InvalidJobTransitionError(f"Cannot fail a job that is {self.status.value}")
        return replace(self, status=JobStatus.FAILED, error=error, updated_at=now)

    def _require(self, expected: JobStatus, action: str) -> None:
        if self.status is not expected:
            raise InvalidJobTransitionError(f"Cannot {action} a job that is {self.status.value}")
