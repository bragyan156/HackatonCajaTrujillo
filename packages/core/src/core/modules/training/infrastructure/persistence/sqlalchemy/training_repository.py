from uuid import UUID

from core.modules.training.domain.entities import TrainingJob
from core.modules.training.infrastructure.mappers import to_domain, write
from core.modules.training.infrastructure.persistence.sqlalchemy.models import TrainingJobModel
from core.shared.infrastructure.db import SessionFactory
from core.shared.infrastructure.db.store import RunStore


class SqlAlchemyTrainingJobRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._store = RunStore(session_factory, TrainingJobModel, to_domain, write)

    async def add(self, item: TrainingJob) -> TrainingJob:
        return await self._store.add(item)

    async def get(self, item_id: UUID) -> TrainingJob | None:
        return await self._store.get(item_id)

    async def get_by_job_id(self, job_id: UUID) -> TrainingJob | None:
        return await self._store.get_by_job_id(job_id)

    async def update(self, item: TrainingJob) -> TrainingJob:
        return await self._store.update_run(item)

    async def list(self) -> list[TrainingJob]:
        return await self._store.list_recent()
