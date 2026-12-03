from api.modules.job.schemas import JobAcceptedOut
from api.modules.training.schemas import TrainingJobOut, TrainingStartIn
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.training import Algorithm, TrainingService


async def list_training_jobs(service: TrainingService) -> DataResponse[list[TrainingJobOut]]:
    jobs = await service.list_training_jobs()
    return DataResponse(data=[TrainingJobOut.from_domain(j) for j in jobs])


async def start_training(
    service: TrainingService, actor: Principal, body: TrainingStartIn
) -> DataResponse[JobAcceptedOut]:
    training = await service.start(
        actor,
        body.dataset_version_id,
        body.target_column,
        Algorithm(body.algorithm),
        body.hyperparameters,
    )
    assert training.job_id is not None
    return DataResponse(data=JobAcceptedOut(job_id=training.job_id))
