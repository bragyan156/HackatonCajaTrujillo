from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from typing import Any, Self
from uuid import UUID

from core.shared.domain.errors import ConflictError
from core.shared.domain.run_status import RunStatus


class Algorithm(StrEnum):
    RANDOM_FOREST = "random_forest"
    LOGISTIC_REGRESSION = "logistic_regression"
    LINEAR_REGRESSION = "linear_regression"


@dataclass(frozen=True, slots=True)
class TrainingJob:
    id: UUID
    dataset_version_id: UUID
    target_column: str
    algorithm: Algorithm
    hyperparameters: Mapping[str, Any]
    job_id: UUID | None
    status: RunStatus
    metrics: Mapping[str, Any] | None
    error: str | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    def start(self, now: datetime) -> Self:
        if self.status is not RunStatus.QUEUED:
            raise ConflictError(f"Cannot start a training job that is {self.status.value}")
        return replace(self, status=RunStatus.RUNNING, updated_at=now)

    def succeed(self, metrics: Mapping[str, Any], now: datetime) -> Self:
        if self.status is not RunStatus.RUNNING:
            raise ConflictError(f"Cannot finish a training job that is {self.status.value}")
        return replace(self, status=RunStatus.SUCCEEDED, metrics=metrics, updated_at=now)

    def fail(self, error: str, now: datetime) -> Self:
        if self.status in (RunStatus.SUCCEEDED, RunStatus.FAILED):
            raise ConflictError(f"Cannot fail a training job that is {self.status.value}")
        return replace(self, status=RunStatus.FAILED, error=error, updated_at=now)
