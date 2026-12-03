from uuid import UUID

from sqlalchemy import select

from core.modules.job.domain.entities import Job, JobStatus, JobType
from core.modules.job.domain.errors import JobNotFoundError
from core.modules.job.infrastructure.mappers import apply_to_model, to_domain, to_model
from core.modules.job.infrastructure.persistence.sqlalchemy.models import JobModel
from core.shared.infrastructure.db import SessionFactory


class SqlAlchemyJobRepository:
    """Each call runs in its own short transaction."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    async def add(self, job: Job) -> Job:
        async with self._session_factory() as session, session.begin():
            session.add(to_model(job))
        return job

    async def get(self, job_id: UUID) -> Job | None:
        async with self._session_factory() as session:
            model = await session.get(JobModel, job_id)
            return to_domain(model) if model else None

    async def update(self, job: Job) -> Job:
        async with self._session_factory() as session, session.begin():
            model = await session.get(JobModel, job.id)
            if model is None:
                raise JobNotFoundError(job.id)
            apply_to_model(model, job)
        return job

    async def list(
        self, job_type: JobType | None = None, status: JobStatus | None = None
    ) -> list[Job]:
        stmt = select(JobModel).order_by(JobModel.created_at.desc())
        if job_type is not None:
            stmt = stmt.where(JobModel.type == job_type.value)
        if status is not None:
            stmt = stmt.where(JobModel.status == status.value)
        async with self._session_factory() as session:
            return [to_domain(m) for m in (await session.scalars(stmt)).all()]
