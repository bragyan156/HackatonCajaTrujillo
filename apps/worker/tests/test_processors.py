"""Processors run in Celery eager mode against an in-memory container.

Tests are synchronous because each task starts its own event loop (``asyncio.run``).
"""

import asyncio
from typing import Any
from uuid import UUID

from core.container import Container
from core.modules.cleaning import CleaningStep, StepType
from core.modules.job import JobStatus
from core.modules.source import SourceType
from core.modules.training import Algorithm
from core.shared.domain.run_status import RunStatus
from tests.conftest import ANALYST
from worker.processors.batch_inference_processor import process_batch_inference
from worker.processors.cleaning_processor import process_cleaning
from worker.processors.extraction_processor import process_extraction
from worker.processors.training_processor import process_training


def job_result(container: Container, job_id: UUID | None) -> dict[str, Any]:
    assert job_id is not None
    job = asyncio.run(container.job_service.get(job_id))
    assert job.status is JobStatus.SUCCEEDED, job.error
    assert job.result is not None
    return dict(job.result)


def test_extraction_cleaning_training_inference_chain(container: Container) -> None:
    async def prepare() -> tuple[UUID, UUID]:
        source = await container.source_service.create_source(ANALYST, "s", SourceType.API, {})
        dataset = await container.dataset_service.create_dataset(ANALYST, "d")
        return source.id, dataset.id

    source_id, dataset_id = asyncio.run(prepare())

    # 1. extraction -> raw version
    run = asyncio.run(container.extraction_service.start(ANALYST, source_id, dataset_id))
    assert run.job_id is not None
    process_extraction.apply(kwargs={"job_id": str(run.job_id)}).get()
    raw_id = UUID(job_result(container, run.job_id)["dataset_version_id"])

    # 2. cleaning -> cleaned version with a quality report
    async def start_cleaning() -> Any:
        pipeline = await container.cleaning_service.create_pipeline(
            ANALYST,
            "p",
            dataset_id,
            [
                CleaningStep(StepType.DEDUPE),
                CleaningStep(StepType.NULL_STRATEGY, {"strategy": "mean", "columns": ["income"]}),
            ],
        )
        return await container.cleaning_service.start_run(ANALYST, pipeline.id, raw_id)

    cleaning = asyncio.run(start_cleaning())
    process_cleaning.apply(kwargs={"job_id": str(cleaning.job_id)}).get()
    cleaned = job_result(container, cleaning.job_id)
    assert cleaned["quality_passed"] is True and cleaned["row_count"] == 9
    cleaned_id = UUID(cleaned["dataset_version_id"])

    # 3. training -> staging model version
    training = asyncio.run(
        container.training_service.start(
            ANALYST, cleaned_id, "segment", Algorithm.RANDOM_FOREST, {"n_estimators": 5}
        )
    )
    process_training.apply(kwargs={"job_id": str(training.job_id)}).get()
    trained = job_result(container, training.job_id)
    model_id = UUID(trained["model_id"])
    assert trained["model_version"] == 1 and "accuracy" in trained["metrics"]

    # 4. promote, then online and batch inference
    asyncio.run(container.model_registry_service.promote(ANALYST, model_id, 1))
    predictions, version = asyncio.run(
        container.inference_service.predict(model_id, [{"id": 1, "age": 30, "income": 50000.0}])
    )
    assert version == 1 and predictions[0] in ("a", "b")

    batch = asyncio.run(container.inference_service.start_batch(ANALYST, model_id, cleaned_id))
    process_batch_inference.apply(kwargs={"job_id": str(batch.job_id)}).get()
    output = job_result(container, batch.job_id)
    assert output["row_count"] == 9
    assert asyncio.run(container.storage.exists(output["output_path"]))

    states = [r.status for r in asyncio.run(container.extraction_service.list_runs())]
    assert states == [RunStatus.SUCCEEDED]


def test_failed_extraction_marks_job_failed_without_raising_in_the_task(
    container: Container,
) -> None:
    class Broken:
        source_type = SourceType.API

        async def fetch_csv(self, config: Any, credentials: Any) -> bytes:
            raise ConnectionError("upstream down")

    container.source_service._connectors = {SourceType.API: Broken()}

    async def start() -> UUID:
        source = await container.source_service.create_source(ANALYST, "s", SourceType.API, {})
        dataset = await container.dataset_service.create_dataset(ANALYST, "d")
        run = await container.extraction_service.start(ANALYST, source.id, dataset.id)
        assert run.job_id is not None
        return run.job_id

    job_id = asyncio.run(start())
    process_extraction.apply(kwargs={"job_id": str(job_id)}).get()
    job = asyncio.run(container.job_service.get(job_id))
    assert job.status is JobStatus.FAILED and job.error == "upstream down"
