from collections.abc import Mapping
from typing import Any
from uuid import UUID

import pytest

from core.modules.job.application.services.job_service import JobService
from core.modules.job.domain.entities import JobStatus, JobType
from core.modules.job.domain.errors import JobNotFoundError
from core.shared.infrastructure.queue import InlineJobQueue
from core.testing import FixedClock, InMemoryJobRepository, SequentialIds


@pytest.fixture
def repo() -> InMemoryJobRepository:
    return InMemoryJobRepository()


@pytest.fixture
def queue() -> InlineJobQueue:
    return InlineJobQueue()


@pytest.fixture
def service(
    repo: InMemoryJobRepository, queue: InlineJobQueue, clock: FixedClock, ids: SequentialIds
) -> JobService:
    return JobService(repo, queue, clock, ids)


async def test_create_persists_a_queued_job_and_enqueues_it(
    service: JobService, queue: InlineJobQueue
) -> None:
    job = await service.create_and_enqueue(JobType.IMAGE_EXTRACTION, {"x": 1}, created_by=None)
    assert job.status is JobStatus.QUEUED
    assert (await service.get(job.id)) == job
    assert queue.enqueued == [("image_extraction", job.id, {"x": 1})]


async def test_enqueue_failure_marks_the_job_failed_and_propagates(
    repo: InMemoryJobRepository, clock: FixedClock, ids: SequentialIds
) -> None:
    class BrokenQueue:
        async def enqueue(self, job_type: str, job_id: UUID, payload: Mapping[str, Any]) -> None:
            raise ConnectionError("broker down")

    service = JobService(repo, BrokenQueue(), clock, ids)
    with pytest.raises(ConnectionError):
        await service.create_and_enqueue(JobType.IMAGE_EXTRACTION, {}, created_by=None)
    (stored,) = await service.list()
    assert stored.status is JobStatus.FAILED
    assert stored.error is not None and "broker down" in stored.error


async def test_get_unknown_job_raises_not_found(service: JobService) -> None:
    with pytest.raises(JobNotFoundError):
        await service.get(UUID(int=404))


async def test_worker_lifecycle_updates_are_persisted(service: JobService) -> None:
    job = await service.create_and_enqueue(JobType.IMAGE_EXTRACTION, {}, created_by=None)
    await service.mark_running(job.id)
    await service.update_progress(job.id, 50, log="half")
    done = await service.mark_succeeded(job.id, {"rows": 10})
    assert done.status is JobStatus.SUCCEEDED
    assert done.logs == ("half",)
    assert (await service.get(job.id)).result == {"rows": 10}


async def test_mark_failed_stores_the_error(service: JobService) -> None:
    job = await service.create_and_enqueue(JobType.IMAGE_EXTRACTION, {}, created_by=None)
    await service.mark_running(job.id)
    failed = await service.mark_failed(job.id, "bad source")
    assert failed.status is JobStatus.FAILED and failed.error == "bad source"


async def test_list_filters_by_type_and_status(service: JobService) -> None:
    a = await service.create_and_enqueue(JobType.IMAGE_EXTRACTION, {}, created_by=None)
    await service.create_and_enqueue(JobType.IMAGE_EXTRACTION, {}, created_by=None)
    await service.mark_running(a.id)
    assert len(await service.list(job_type=JobType.IMAGE_EXTRACTION)) == 2
    assert [j.id for j in await service.list(status=JobStatus.RUNNING)] == [a.id]
    assert len(await service.list()) == 2
