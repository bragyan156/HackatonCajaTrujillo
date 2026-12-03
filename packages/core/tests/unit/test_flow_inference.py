from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth.domain.entities import Principal
from core.modules.dataset.domain.entities import DatasetVersion
from core.modules.job.domain.entities import JobStatus
from core.modules.model_registry.domain.errors import NoProductionVersionError
from core.shared.domain.errors import ForbiddenError, ValidationError
from core.shared.domain.run_status import RunStatus
from core.testing import SAMPLE_CSV, FakePredictor


async def production_model(container: Container, actor: Principal) -> UUID:
    registry = container.model_registry_service
    version = await registry.register_version(
        model_name="m", algorithm="random_forest", artifact=b"v1", metrics={}
    )
    await registry.promote(actor, version.model_id, 1)
    return version.model_id


async def test_predict_uses_the_production_version(
    container: Container, analyst: Principal
) -> None:
    model_id = await production_model(container, analyst)
    predictions, version = await container.inference_service.predict(model_id, [{"a": 1, "b": 2}])
    assert predictions == [2] and version == 1


async def test_predict_requires_production_and_rows(
    container: Container, analyst: Principal
) -> None:
    version = await container.model_registry_service.register_version(
        model_name="m", algorithm="x", artifact=b"v1", metrics={}
    )
    with pytest.raises(NoProductionVersionError):
        await container.inference_service.predict(version.model_id, [{"a": 1}])
    await container.model_registry_service.promote(analyst, version.model_id, 1)
    with pytest.raises(ValidationError):
        await container.inference_service.predict(version.model_id, [])


async def test_loaded_model_is_cached_and_swapped_on_promotion(
    container: Container, analyst: Principal
) -> None:
    predictor = container.predictor
    assert isinstance(predictor, FakePredictor)
    model_id = await production_model(container, analyst)
    await container.inference_service.predict(model_id, [{"a": 1}])
    await container.inference_service.predict(model_id, [{"a": 1}])
    assert predictor.loads == 1

    registry = container.model_registry_service
    await registry.register_version(model_name="m", algorithm="x", artifact=b"v2", metrics={})
    await registry.promote(analyst, model_id, 2)
    _, version = await container.inference_service.predict(model_id, [{"a": 1}])
    assert version == 2 and predictor.loads == 2


async def batch_setup(container: Container, actor: Principal) -> tuple[UUID, DatasetVersion]:
    model_id = await production_model(container, actor)
    dataset = await container.dataset_service.create_dataset(actor, "d")
    return model_id, await container.dataset_version_service.register_csv(dataset.id, SAMPLE_CSV)


async def test_batch_writes_predictions_to_reports_and_records_a_batch_row(
    container: Container, analyst: Principal
) -> None:
    model_id, version = await batch_setup(container, analyst)
    batch = await container.inference_service.start_batch(analyst, model_id, version.id)
    assert batch.status is RunStatus.QUEUED and batch.job_id is not None

    await container.inference_service.execute_batch(batch.job_id)

    (done,) = await container.inference_service.list_batches()
    assert done.status is RunStatus.SUCCEEDED and done.row_count == 5
    assert done.output_path == f"reports/{version.dataset_id}/predictions/{batch.id}.parquet"
    assert await container.storage.exists(done.output_path)
    assert (await container.job_service.get(batch.job_id)).status is JobStatus.SUCCEEDED


async def test_batch_requires_writer_role_and_production_model(
    container: Container, analyst: Principal, viewer: Principal
) -> None:
    model_id, version = await batch_setup(container, analyst)
    with pytest.raises(ForbiddenError):
        await container.inference_service.start_batch(viewer, model_id, version.id)
    other = await container.model_registry_service.register_version(
        model_name="staging-only", algorithm="x", artifact=b"a", metrics={}
    )
    with pytest.raises(NoProductionVersionError):
        await container.inference_service.start_batch(analyst, other.model_id, version.id)
