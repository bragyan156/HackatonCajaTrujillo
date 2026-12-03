from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel

from core.modules.job import Job

JobTypeName = Literal["extraction", "cleaning", "training", "batch_inference", "image_extraction"]
JobStatusName = Literal["queued", "running", "succeeded", "failed"]


class JobOut(BaseModel):
    id: UUID
    type: JobTypeName
    status: JobStatusName
    progress: int
    logs: list[str]
    error: str | None
    payload: dict[str, Any]
    result: dict[str, Any] | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, job: Job) -> "JobOut":
        return cls(
            id=job.id,
            type=job.type.value,
            status=job.status.value,
            progress=job.progress,
            logs=list(job.logs),
            error=job.error,
            payload=dict(job.payload),
            result=dict(job.result) if job.result is not None else None,
            created_by=job.created_by,
            created_at=job.created_at,
            updated_at=job.updated_at,
        )


class JobAcceptedOut(BaseModel):
    """Body of ``202`` responses that enqueue background work."""

    job_id: UUID
