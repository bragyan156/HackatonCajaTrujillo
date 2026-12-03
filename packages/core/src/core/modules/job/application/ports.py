from typing import Protocol
from uuid import UUID

from core.modules.job.domain.entities import Job, JobStatus, JobType


class JobRepositoryPort(Protocol):
    async def add(self, job: Job) -> Job: ...

    async def get(self, job_id: UUID) -> Job | None: ...

    async def update(self, job: Job) -> Job: ...

    async def list(
        self, job_type: JobType | None = None, status: JobStatus | None = None
    ) -> list[Job]: ...
