from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel

from core.modules.model_registry import ModelDetail, ModelVersion

StageName = Literal["staging", "production", "archived"]


class ModelVersionOut(BaseModel):
    id: UUID
    model_id: UUID
    version: int
    stage: StageName
    algorithm: str
    training_job_id: UUID | None
    dataset_version_id: UUID | None
    metrics: dict[str, Any]
    artifact_path: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, version: ModelVersion) -> "ModelVersionOut":
        return cls(
            id=version.id,
            model_id=version.model_id,
            version=version.version,
            stage=version.stage.value,
            algorithm=version.algorithm,
            training_job_id=version.training_job_id,
            dataset_version_id=version.dataset_version_id,
            metrics=dict(version.metrics),
            artifact_path=version.artifact_path,
            created_at=version.created_at,
            updated_at=version.updated_at,
        )


class ModelOut(BaseModel):
    id: UUID
    name: str
    description: str | None
    versions: list[ModelVersionOut]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, detail: ModelDetail) -> "ModelOut":
        return cls(
            id=detail.model.id,
            name=detail.model.name,
            description=detail.model.description,
            versions=[ModelVersionOut.from_domain(v) for v in detail.versions],
            created_at=detail.model.created_at,
            updated_at=detail.model.updated_at,
        )
