from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from typing import Any, Self
from uuid import UUID


class ModelStage(StrEnum):
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"


@dataclass(frozen=True, slots=True)
class Model:
    id: UUID
    name: str
    description: str | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class ModelVersion:
    id: UUID
    model_id: UUID
    version: int
    stage: ModelStage
    algorithm: str
    training_job_id: UUID | None
    dataset_version_id: UUID | None
    metrics: Mapping[str, Any]
    artifact_path: str
    created_at: datetime
    updated_at: datetime

    def with_stage(self, stage: ModelStage, now: datetime) -> Self:
        return replace(self, stage=stage, updated_at=now)


@dataclass(frozen=True, slots=True)
class ModelDetail:
    model: Model
    versions: tuple[ModelVersion, ...]  # newest first
