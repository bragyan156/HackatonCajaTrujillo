from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth.domain.entities import Principal
from core.modules.dataset.domain.entities import Dataset
from core.modules.job.domain.entities import JobStatus
from core.modules.source.domain.entities import SourceType
from core.shared.domain.errors import ForbiddenError, NotFoundError
from core.shared.domain.run_status import RunStatus


async def setup(container: Container, actor: Principal) -> tuple[UUID, Dataset]:
    source = await container.source_service.create_source(actor, "s", SourceType.FILE, {})
    dataset = await container.dataset_service.create_dataset(actor, "d")
    return source.id, dataset


async def test_start_creates_a_queued_run_and_job_without_extracting(
    container: Container, analyst: Principal
) -> None:
    source_id, dataset = await setup(container, analyst)
    run = await container.extraction_service.start(analyst, source_id, dataset.id)
    assert run.status is RunStatus.QUEUED and run.job_id is not None
    job = await container.job_service.get(run.job_id)
    assert job.status is JobStatus.QUEUED and job.type.value == "extraction"
    assert (await container.dataset_service.get_dataset_detail(dataset.id)).versions == ()


async def test_execute_writes_raw_parquet_and_registers_a_version(
    container: Container, analyst: Principal
) -> None:
    source_id, dataset = await setup(container, analyst)
    run = await container.extraction_service.start(analyst, source_id, dataset.id)
    assert run.job_id is not None
    await container.extraction_service.execute(run.job_id)

    done = await container.extraction_service.get_run(run.id)
    assert done.status is RunStatus.SUCCEEDED and done.row_count == 5
    (version,) = (await container.dataset_service.get_dataset_detail(dataset.id)).versions
    assert version.storage_path.value == f"raw/{dataset.id}/{run.id}.parquet"
    assert done.dataset_version_id == version.id
    job = await container.job_service.get(run.job_id)
    assert job.status is JobStatus.SUCCEEDED and job.result is not None
    assert job.result["dataset_version_id"] == str(version.id)


async def test_failures_are_tracked_on_run_and_job(
    container: Container, analyst: Principal
) -> None:
    source_id, dataset = await setup(container, analyst)
    run = await container.extraction_service.start(analyst, source_id, dataset.id)
    assert run.job_id is not None

    async def broken(_: UUID) -> bytes:
        raise NotFoundError("file missing")

    container.source_service.fetch_csv = broken  # type: ignore[method-assign]
    await container.extraction_service.execute(run.job_id)
    failed = await container.extraction_service.get_run(run.id)
    assert failed.status is RunStatus.FAILED and failed.error == "file missing"
    assert (await container.job_service.get(run.job_id)).status is JobStatus.FAILED


async def test_viewer_cannot_start_and_unknown_refs_are_not_found(
    container: Container, analyst: Principal, viewer: Principal
) -> None:
    source_id, dataset = await setup(container, analyst)
    with pytest.raises(ForbiddenError):
        await container.extraction_service.start(viewer, source_id, dataset.id)
    with pytest.raises(NotFoundError):
        await container.extraction_service.start(analyst, UUID(int=404), dataset.id)
    with pytest.raises(NotFoundError):
        await container.extraction_service.start(analyst, source_id, UUID(int=404))
