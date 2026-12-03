from api.modules.inference.schemas import BatchStartIn, PredictIn, PredictOut
from api.modules.job.schemas import JobAcceptedOut
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.inference import InferenceService


async def predict(service: InferenceService, body: PredictIn) -> DataResponse[PredictOut]:
    predictions, version = await service.predict(body.model_id, body.rows)
    return DataResponse(data=PredictOut(predictions=predictions, model_version=version))


async def start_batch(
    service: InferenceService, actor: Principal, body: BatchStartIn
) -> DataResponse[JobAcceptedOut]:
    batch = await service.start_batch(actor, body.model_id, body.dataset_version_id)
    assert batch.job_id is not None
    return DataResponse(data=JobAcceptedOut(job_id=batch.job_id))
