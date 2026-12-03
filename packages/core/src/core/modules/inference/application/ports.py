from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from core.modules.inference.domain.entities import PredictionBatch


class PredictionBatchRepositoryPort(Protocol):
    async def add(self, batch: PredictionBatch) -> PredictionBatch: ...

    async def get_by_job_id(self, job_id: UUID) -> PredictionBatch | None: ...

    async def update(self, batch: PredictionBatch) -> PredictionBatch: ...

    async def list(self) -> list[PredictionBatch]: ...


@dataclass(frozen=True, slots=True)
class PredictedTable:
    parquet: bytes
    row_count: int


class PredictorPort(Protocol):
    """Turns a stored model artifact into predictions. The loaded model is opaque."""

    def load(self, artifact: bytes) -> Any: ...

    def predict(self, model: Any, rows: Sequence[Mapping[str, Any]]) -> list[Any]: ...

    def predict_parquet(self, model: Any, parquet: bytes) -> PredictedTable:
        """The input table plus a ``prediction`` column."""
        ...
