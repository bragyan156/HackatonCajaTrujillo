from uuid import UUID

from api.modules.cleaning.schemas import (
    CleaningPipelineOut,
    CleaningRunOut,
    CleaningRunStartIn,
    PipelineCreateIn,
    to_steps,
)
from api.modules.job.schemas import JobAcceptedOut
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.cleaning import CleaningService


async def list_pipelines(
    service: CleaningService, dataset_id: UUID | None
) -> DataResponse[list[CleaningPipelineOut]]:
    pipelines = await service.list_pipelines(dataset_id)
    return DataResponse(data=[CleaningPipelineOut.from_domain(p) for p in pipelines])


async def create_pipeline(
    service: CleaningService, actor: Principal, body: PipelineCreateIn
) -> DataResponse[CleaningPipelineOut]:
    pipeline = await service.create_pipeline(
        actor, body.name, body.dataset_id, to_steps(body.steps)
    )
    return DataResponse(data=CleaningPipelineOut.from_domain(pipeline))


async def list_runs(service: CleaningService) -> DataResponse[list[CleaningRunOut]]:
    return DataResponse(data=[CleaningRunOut.from_domain(r) for r in await service.list_runs()])


async def start_run(
    service: CleaningService, actor: Principal, body: CleaningRunStartIn
) -> DataResponse[JobAcceptedOut]:
    run = await service.start_run(actor, body.pipeline_id, body.dataset_version_id)
    assert run.job_id is not None
    return DataResponse(data=JobAcceptedOut(job_id=run.job_id))
