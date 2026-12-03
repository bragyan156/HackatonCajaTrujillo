from uuid import UUID

from sqlalchemy.exc import IntegrityError

from core.modules.cleaning.domain.entities import CleaningPipeline, CleaningRun
from core.modules.cleaning.domain.errors import DuplicatePipelineError
from core.modules.cleaning.infrastructure.mappers import (
    pipeline_to_domain,
    pipeline_write,
    run_to_domain,
    run_write,
)
from core.modules.cleaning.infrastructure.persistence.sqlalchemy.models import (
    CleaningPipelineModel,
    CleaningRunModel,
)
from core.shared.infrastructure.db import SessionFactory
from core.shared.infrastructure.db.store import EntityStore, RunStore


class SqlAlchemyPipelineRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._store = EntityStore(
            session_factory, CleaningPipelineModel, pipeline_to_domain, pipeline_write
        )

    async def add(self, pipeline: CleaningPipeline) -> CleaningPipeline:
        try:
            return await self._store.add(pipeline)
        except IntegrityError as exc:
            raise DuplicatePipelineError(pipeline.name) from exc

    async def get(self, pipeline_id: UUID) -> CleaningPipeline | None:
        return await self._store.get(pipeline_id)

    async def get_by_name(self, dataset_id: UUID, name: str) -> CleaningPipeline | None:
        stmt = self._store.query().where(
            CleaningPipelineModel.dataset_id == dataset_id, CleaningPipelineModel.name == name
        )
        return await self._store.select_one(stmt)

    async def list(self, dataset_id: UUID | None = None) -> list[CleaningPipeline]:
        stmt = self._store.query().order_by(CleaningPipelineModel.created_at.desc())
        if dataset_id is not None:
            stmt = stmt.where(CleaningPipelineModel.dataset_id == dataset_id)
        return list(await self._store.select_all(stmt))


class SqlAlchemyCleaningRunRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._store = RunStore(session_factory, CleaningRunModel, run_to_domain, run_write)

    async def add(self, run: CleaningRun) -> CleaningRun:
        return await self._store.add(run)

    async def get(self, run_id: UUID) -> CleaningRun | None:
        return await self._store.get(run_id)

    async def get_by_job_id(self, job_id: UUID) -> CleaningRun | None:
        return await self._store.get_by_job_id(job_id)

    async def update(self, run: CleaningRun) -> CleaningRun:
        return await self._store.update_run(run)

    async def list(self) -> list[CleaningRun]:
        return await self._store.list_recent()
