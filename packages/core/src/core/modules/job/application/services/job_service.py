from collections.abc import Mapping
from typing import Any
from uuid import UUID

from core.modules.job.application.ports import JobRepositoryPort
from core.modules.job.domain.entities import Job, JobStatus, JobType
from core.modules.job.domain.errors import JobNotFoundError
from core.shared.application.ports import ClockPort, IdGeneratorPort, JobQueuePort


class JobService:
    def __init__(
        self,
        jobs: JobRepositoryPort,
        queue: JobQueuePort,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._jobs = jobs
        self._queue = queue
        self._clock = clock
        self._ids = ids

    async def create(
        self, job_type: JobType, payload: Mapping[str, Any], created_by: UUID | None
    ) -> Job:
        """Persist a queued job without enqueueing it (so a run record can reference it first)."""
        return await self._jobs.add(
            Job.queued(
                job_id=self._ids.new_id(),
                job_type=job_type,
                payload=payload,
                created_by=created_by,
                now=self._clock.now(),
            )
        )

    async def enqueue(self, job: Job) -> None:
        try:
            await self._queue.enqueue(job.type.value, job.id, job.payload)
        except Exception as exc:
            failed = job.fail(f"enqueue failed: {exc}", self._clock.now())
            await self._jobs.update(failed)
            raise

    async def create_and_enqueue(
        self, job_type: JobType, payload: Mapping[str, Any], created_by: UUID | None
    ) -> Job:
        job = await self.create(job_type, payload, created_by)
        await self.enqueue(job)
        return job

    async def get(self, job_id: UUID) -> Job:
        job = await self._jobs.get(job_id)
        if job is None:
            raise JobNotFoundError(job_id)
        return job

    async def list(
        self, job_type: JobType | None = None, status: JobStatus | None = None
    ) -> list[Job]:
        return await self._jobs.list(job_type, status)

    async def mark_running(self, job_id: UUID) -> Job:
        job = await self.get(job_id)
        return await self._jobs.update(job.start(self._clock.now()))

    async def update_progress(self, job_id: UUID, progress: int, log: str | None = None) -> Job:
        job = await self.get(job_id)
        return await self._jobs.update(job.with_progress(progress, self._clock.now(), log))

    async def mark_succeeded(self, job_id: UUID, result: Mapping[str, Any] | None = None) -> Job:
        job = await self.get(job_id)
        return await self._jobs.update(job.succeed(result, self._clock.now()))

    async def mark_failed(self, job_id: UUID, error: str) -> Job:
        job = await self.get(job_id)
        return await self._jobs.update(job.fail(error, self._clock.now()))
