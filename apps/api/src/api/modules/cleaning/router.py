from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from api.deps import get_cleaning_service, get_principal
from api.modules.cleaning import controller
from api.modules.cleaning.schemas import (
    CleaningPipelineOut,
    CleaningRunOut,
    CleaningRunStartIn,
    PipelineCreateIn,
)
from api.modules.job.schemas import JobAcceptedOut
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.cleaning import CleaningService

router = APIRouter(prefix="/cleaning", tags=["cleaning"], responses=ERROR_RESPONSES)

Cleaning = Annotated[CleaningService, Depends(get_cleaning_service)]
Actor = Annotated[Principal, Depends(get_principal)]


@router.get("/pipelines", operation_id="listCleaningPipelines")
async def list_pipelines(
    service: Cleaning, dataset_id: UUID | None = None
) -> DataResponse[list[CleaningPipelineOut]]:
    return await controller.list_pipelines(service, dataset_id)


@router.post("/pipelines", status_code=201, operation_id="createCleaningPipeline")
async def create_pipeline(
    body: PipelineCreateIn, service: Cleaning, actor: Actor
) -> DataResponse[CleaningPipelineOut]:
    return await controller.create_pipeline(service, actor, body)


@router.get("/runs", operation_id="listCleaningRuns")
async def list_runs(service: Cleaning) -> DataResponse[list[CleaningRunOut]]:
    return await controller.list_runs(service)


@router.post("/runs", status_code=202, operation_id="startCleaningRun")
async def start_run(
    body: CleaningRunStartIn, service: Cleaning, actor: Actor
) -> DataResponse[JobAcceptedOut]:
    return await controller.start_run(service, actor, body)
