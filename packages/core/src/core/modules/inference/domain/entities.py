from dataclasses import dataclass, replace
from datetime import datetime
from typing import Self
from uuid import UUID

from core.shared.domain.errors import ConflictError
from core.shared.domain.run_status import RunStatus


@dataclass(frozen=True, slots=True)
class PredictionBatch:
    id: UUID
    model_version_id: UUID
    dataset_version_id: UUID
    job_id: UUID | None
    status: RunStatus
    output_path: str | None
    row_count: int | None
    error: str | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    def start(self, now: datetime) -> Self:
        if self.status is not RunStatus.QUEUED:
            raise ConflictError(f"Cannot start a batch that is {self.status.value}")
        return replace(self, status=RunStatus.RUNNING, updated_at=now)

    def succeed(self, output_path: str, row_count: int, now: datetime) -> Self:
        if self.status is not RunStatus.RUNNING:
            raise ConflictError(f"Cannot finish a batch that is {self.status.value}")
        return replace(
            self,
            status=RunStatus.SUCCEEDED,
            output_path=output_path,
            row_count=row_count,
            updated_at=now,
        )

    def fail(self, error: str, now: datetime) -> Self:
        if self.status in (RunStatus.SUCCEEDED, RunStatus.FAILED):
            raise ConflictError(f"Cannot fail a batch that is {self.status.value}")
        return replace(self, status=RunStatus.FAILED, error=error, updated_at=now)
