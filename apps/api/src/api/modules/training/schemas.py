from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from core.modules.training import TrainingJob

AlgorithmName = Literal["random_forest", "logistic_regression", "linear_regression"]
RunStatusName = Literal["queued", "running", "succeeded", "failed"]


class TrainingStartIn(BaseModel):
    dataset_version_id: UUID
    target_column: str = Field(min_length=1, max_length=200)
    algorithm: AlgorithmName
    hyperparameters: dict[str, Any] = Field(default_factory=dict)


class TrainingJobOut(BaseModel):
    id: UUID
    dataset_version_id: UUID
    target_column: str
    algorithm: AlgorithmName
    hyperparameters: dict[str, Any]
    job_id: UUID | None
    status: RunStatusName
    metrics: dict[str, Any] | None
    error: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, job: TrainingJob) -> "TrainingJobOut":
        return cls(
            id=job.id,
            dataset_version_id=job.dataset_version_id,
            target_column=job.target_column,
            algorithm=job.algorithm.value,
            hyperparameters=dict(job.hyperparameters),
            job_id=job.job_id,
            status=job.status.value,
            metrics=dict(job.metrics) if job.metrics is not None else None,
            error=job.error,
            created_at=job.created_at,
            updated_at=job.updated_at,
        )
