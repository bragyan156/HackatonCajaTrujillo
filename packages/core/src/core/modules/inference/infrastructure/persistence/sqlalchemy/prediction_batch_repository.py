from uuid import UUID

from core.modules.inference.domain.entities import PredictionBatch
from core.modules.inference.infrastructure.mappers import to_domain, write
from core.modules.inference.infrastructure.persistence.sqlalchemy.models import PredictionBatchModel
from core.shared.infrastructure.db import SessionFactory
from core.shared.infrastructure.db.store import RunStore


class SqlAlchemyPredictionBatchRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._store = RunStore(session_factory, PredictionBatchModel, to_domain, write)

    async def add(self, item: PredictionBatch) -> PredictionBatch:
        return await self._store.add(item)

    async def get(self, item_id: UUID) -> PredictionBatch | None:
        return await self._store.get(item_id)

    async def get_by_job_id(self, job_id: UUID) -> PredictionBatch | None:
        return await self._store.get_by_job_id(job_id)

    async def update(self, item: PredictionBatch) -> PredictionBatch:
        return await self._store.update_run(item)

    async def list(self) -> list[PredictionBatch]:
        return await self._store.list_recent()
