from uuid import UUID

from core.modules.extraction.domain.entities import ExtractionRun
from core.modules.extraction.infrastructure.mappers import to_domain, write
from core.modules.extraction.infrastructure.persistence.sqlalchemy.models import ExtractionRunModel
from core.shared.infrastructure.db import SessionFactory
from core.shared.infrastructure.db.store import RunStore


class SqlAlchemyExtractionRunRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._store = RunStore(session_factory, ExtractionRunModel, to_domain, write)

    async def add(self, item: ExtractionRun) -> ExtractionRun:
        return await self._store.add(item)

    async def get(self, item_id: UUID) -> ExtractionRun | None:
        return await self._store.get(item_id)

    async def get_by_job_id(self, job_id: UUID) -> ExtractionRun | None:
        return await self._store.get_by_job_id(job_id)

    async def update(self, item: ExtractionRun) -> ExtractionRun:
        return await self._store.update_run(item)

    async def list(self) -> list[ExtractionRun]:
        return await self._store.list_recent()
