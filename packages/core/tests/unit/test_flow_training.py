from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth.domain.entities import Principal
from core.modules.dataset.domain.entities import DatasetVersion
from core.modules.job.domain.entities import JobStatus
from core.modules.model_registry.domain.entities import ModelStage
from core.modules.training.domain.entities import Algorithm
from core.modules.training.domain.errors import InvalidTrainingRequestError
from core.shared.domain.errors import ForbiddenError, NotFoundError
from core.shared.domain.run_status import RunStatus
from core.testing import SAMPLE_CSV


async def version(container: Container, actor: Principal) -> DatasetVersion:
    dataset = await container.dataset_service.create_dataset(actor, "d")
    return await container.dataset_version_service.register_csv(dataset.id, SAMPLE_CSV)


async def test_start_validates_target_column_and_permissions(
    container: Container, analyst: Principal, viewer: Principal
) -> None:
    v = await version(container, analyst)
    service = container.training_service
    with pytest.raises(InvalidTrainingRequestError):
        await service.start(analyst, v.id, "nope", Algorithm.RANDOM_FOREST, {})
    with pytest.raises(ForbiddenError):
        await service.start(viewer, v.id, "label", Algorithm.RANDOM_FOREST, {})
    with pytest.raises(NotFoundError):
        await service.start(analyst, UUID(int=404), "label", Algorithm.RANDOM_FOREST, {})


async def test_execute_trains_registers_a_staging_model_version_and_records_metrics(
    container: Container, analyst: Principal
) -> None:
    v = await version(container, analyst)
    service = container.training_service
    training = await service.start(analyst, v.id, "label", Algorithm.LOGISTIC_REGRESSION, {"C": 1})
    assert training.status is RunStatus.QUEUED and training.job_id is not None

    await service.execute(training.job_id)

    done = await service.get_training_job(training.id)
    assert done.status is RunStatus.SUCCEEDED and done.metrics == {"accuracy": 1.0}
    (model,) = await container.model_registry_service.list_models()
    (model_version,) = model.versions
    assert model_version.stage is ModelStage.STAGING
    assert model_version.training_job_id == training.id
    assert model_version.dataset_version_id == v.id
    assert model_version.algorithm == "logistic_regression"
    job = await container.job_service.get(training.job_id)
    assert job.status is JobStatus.SUCCEEDED and job.result is not None
    assert job.result["model_id"] == str(model.model.id) and job.result["model_version"] == 1


async def test_trainer_failure_is_tracked(container: Container, analyst: Principal) -> None:
    v = await version(container, analyst)
    service = container.training_service
    training = await service.start(analyst, v.id, "label", Algorithm.RANDOM_FOREST, {})
    assert training.job_id is not None

    class Broken:
        async def train(self, *_: object) -> None:
            raise InvalidTrainingRequestError("no numeric features")

    service._trainer = Broken()  # type: ignore[assignment]
    await service.execute(training.job_id)
    failed = await service.get_training_job(training.id)
    assert failed.status is RunStatus.FAILED and failed.error == "no numeric features"
    assert (await container.job_service.get(training.job_id)).status is JobStatus.FAILED
    assert await container.model_registry_service.list_models() == []
