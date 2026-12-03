from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from core.modules.training.domain.entities import Algorithm, TrainingJob


class TrainingJobRepositoryPort(Protocol):
    async def add(self, job: TrainingJob) -> TrainingJob: ...

    async def get(self, training_job_id: UUID) -> TrainingJob | None: ...

    async def get_by_job_id(self, job_id: UUID) -> TrainingJob | None: ...

    async def update(self, job: TrainingJob) -> TrainingJob: ...

    async def list(self) -> list[TrainingJob]: ...


@dataclass(frozen=True, slots=True)
class TrainedModel:
    artifact: bytes
    metrics: Mapping[str, Any]


class ModelTrainerPort(Protocol):
    async def train(
        self,
        parquet: bytes,
        target_column: str,
        algorithm: Algorithm,
        hyperparameters: Mapping[str, Any],
    ) -> TrainedModel:
        """Raise ``InvalidTrainingRequestError`` for unusable data or hyperparameters."""
        ...
