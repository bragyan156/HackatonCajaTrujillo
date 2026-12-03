import json
from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth.domain.entities import Principal
from core.modules.cleaning.domain.entities import CleaningStep, StepType
from core.modules.cleaning.domain.errors import DuplicatePipelineError, PipelineNotFoundError
from core.modules.dataset.domain.entities import DatasetVersion
from core.modules.dataset.domain.value_objects import DatasetStage
from core.modules.job.domain.entities import JobStatus
from core.shared.domain.errors import ForbiddenError, NotFoundError
from core.shared.domain.run_status import RunStatus
from core.testing import SAMPLE_CSV

DEDUPE = [CleaningStep(StepType.DEDUPE)]


async def raw_version(container: Container, actor: Principal) -> DatasetVersion:
    dataset = await container.dataset_service.create_dataset(actor, "d")
    return await container.dataset_version_service.register_csv(dataset.id, SAMPLE_CSV)


async def test_create_pipeline_rules(
    container: Container, analyst: Principal, viewer: Principal
) -> None:
    version = await raw_version(container, analyst)
    service = container.cleaning_service
    pipeline = await service.create_pipeline(analyst, "p", version.dataset_id, DEDUPE)
    assert pipeline.steps == tuple(DEDUPE)
    with pytest.raises(DuplicatePipelineError):
        await service.create_pipeline(analyst, "p", version.dataset_id, DEDUPE)
    with pytest.raises(ForbiddenError):
        await service.create_pipeline(viewer, "q", version.dataset_id, DEDUPE)
    with pytest.raises(NotFoundError):
        await service.create_pipeline(analyst, "q", UUID(int=404), DEDUPE)
    assert [p.id for p in await service.list_pipelines(version.dataset_id)] == [pipeline.id]


async def test_run_creates_cleaned_version_report_and_job_result(
    container: Container, analyst: Principal
) -> None:
    version = await raw_version(container, analyst)
    service = container.cleaning_service
    pipeline = await service.create_pipeline(analyst, "p", version.dataset_id, DEDUPE)
    run = await service.start_run(analyst, pipeline.id, version.id)
    assert run.status is RunStatus.QUEUED and run.job_id is not None

    await service.execute(run.job_id)

    done = await service.get_run(run.id)
    assert done.status is RunStatus.SUCCEEDED and done.output_version_id is not None
    cleaned = await container.dataset_version_service.get_version(done.output_version_id)
    assert cleaned.stage is DatasetStage.CLEANED
    assert cleaned.parent_version_id == version.id
    assert cleaned.row_count == 4
    assert cleaned.storage_path.value == f"clean/{version.dataset_id}/{cleaned.id}.parquet"
    assert cleaned.quality_report is not None and cleaned.quality_report["passed"] is True
    report_path = f"reports/{version.dataset_id}/{cleaned.id}/quality.json"
    assert json.loads(await container.storage.download(report_path)) == dict(cleaned.quality_report)
    assert (await container.job_service.get(run.job_id)).status is JobStatus.SUCCEEDED


async def test_run_on_unknown_pipeline_or_version(container: Container, analyst: Principal) -> None:
    version = await raw_version(container, analyst)
    with pytest.raises(PipelineNotFoundError):
        await container.cleaning_service.start_run(analyst, UUID(int=404), version.id)
    pipeline = await container.cleaning_service.create_pipeline(
        analyst, "p", version.dataset_id, DEDUPE
    )
    with pytest.raises(NotFoundError):
        await container.cleaning_service.start_run(analyst, pipeline.id, UUID(int=404))


async def test_engine_failure_marks_run_and_job_failed(
    container: Container, analyst: Principal
) -> None:
    version = await raw_version(container, analyst)
    service = container.cleaning_service
    pipeline = await service.create_pipeline(analyst, "p", version.dataset_id, DEDUPE)
    run = await service.start_run(analyst, pipeline.id, version.id)
    assert run.job_id is not None

    class Broken:
        async def run(self, *_: object) -> None:
            raise ValueError("bad step")

    service._engine = Broken()  # type: ignore[assignment]
    await service.execute(run.job_id)
    assert (await service.get_run(run.id)).status is RunStatus.FAILED
    job = await container.job_service.get(run.job_id)
    assert job.status is JobStatus.FAILED and job.error == "bad step"
