from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from core.modules.extraction import ExtractionRun

RunStatusName = Literal["queued", "running", "succeeded", "failed"]


class ExtractionStartIn(BaseModel):
    source_id: UUID
    dataset_id: UUID


class ExtractionRunOut(BaseModel):
    id: UUID
    source_id: UUID
    dataset_id: UUID
    job_id: UUID | None
    dataset_version_id: UUID | None
    status: RunStatusName
    row_count: int | None
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, run: ExtractionRun) -> "ExtractionRunOut":
        return cls(
            id=run.id,
            source_id=run.source_id,
            dataset_id=run.dataset_id,
            job_id=run.job_id,
            dataset_version_id=run.dataset_version_id,
            status=run.status.value,
            row_count=run.row_count,
            error=run.error,
            started_at=run.started_at,
            finished_at=run.finished_at,
            created_at=run.created_at,
            updated_at=run.updated_at,
        )
