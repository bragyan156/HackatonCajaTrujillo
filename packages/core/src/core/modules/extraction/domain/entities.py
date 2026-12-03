from dataclasses import dataclass, replace
from datetime import datetime
from typing import Self
from uuid import UUID

from core.shared.domain.errors import ConflictError
from core.shared.domain.run_status import RunStatus


@dataclass(frozen=True, slots=True)
class ExtractionRun:
    id: UUID
    source_id: UUID
    dataset_id: UUID
    job_id: UUID | None
    dataset_version_id: UUID | None
    status: RunStatus
    row_count: int | None
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    def start(self, now: datetime) -> Self:
        if self.status is not RunStatus.QUEUED:
            raise ConflictError(f"Cannot start a run that is {self.status.value}")
        return replace(self, status=RunStatus.RUNNING, started_at=now, updated_at=now)

    def succeed(self, version_id: UUID, row_count: int, now: datetime) -> Self:
        if self.status is not RunStatus.RUNNING:
            raise ConflictError(f"Cannot finish a run that is {self.status.value}")
        return replace(
            self,
            status=RunStatus.SUCCEEDED,
            dataset_version_id=version_id,
            row_count=row_count,
            finished_at=now,
            updated_at=now,
        )

    def fail(self, error: str, now: datetime) -> Self:
        if self.status in (RunStatus.SUCCEEDED, RunStatus.FAILED):
            raise ConflictError(f"Cannot fail a run that is {self.status.value}")
        return replace(self, status=RunStatus.FAILED, error=error, finished_at=now, updated_at=now)
