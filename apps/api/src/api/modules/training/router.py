from typing import Annotated

from fastapi import APIRouter, Depends

from api.deps import get_principal, get_training_service
from api.modules.job.schemas import JobAcceptedOut
from api.modules.training import controller
from api.modules.training.schemas import TrainingJobOut, TrainingStartIn
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.training import TrainingService

router = APIRouter(prefix="/training", tags=["training"], responses=ERROR_RESPONSES)

Training = Annotated[TrainingService, Depends(get_training_service)]


@router.get("/jobs", operation_id="listTrainingJobs")
async def list_training_jobs(service: Training) -> DataResponse[list[TrainingJobOut]]:
    return await controller.list_training_jobs(service)


@router.post("/jobs", status_code=202, operation_id="startTrainingJob")
async def start_training(
    body: TrainingStartIn,
    service: Training,
    actor: Annotated[Principal, Depends(get_principal)],
) -> DataResponse[JobAcceptedOut]:
    return await controller.start_training(service, actor, body)
