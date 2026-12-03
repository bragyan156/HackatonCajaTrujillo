from typing import Annotated

from fastapi import APIRouter, Depends

from api.deps import get_inference_service, get_principal
from api.modules.inference import controller
from api.modules.inference.schemas import BatchStartIn, PredictIn, PredictOut
from api.modules.job.schemas import JobAcceptedOut
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.inference import InferenceService

router = APIRouter(prefix="/inference", tags=["inference"], responses=ERROR_RESPONSES)

Inference = Annotated[InferenceService, Depends(get_inference_service)]


@router.post("/predict", operation_id="predict")
async def predict(body: PredictIn, service: Inference) -> DataResponse[PredictOut]:
    return await controller.predict(service, body)


@router.post("/batch", status_code=202, operation_id="startBatchInference")
async def start_batch(
    body: BatchStartIn,
    service: Inference,
    actor: Annotated[Principal, Depends(get_principal)],
) -> DataResponse[JobAcceptedOut]:
    return await controller.start_batch(service, actor, body)
