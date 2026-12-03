"""Run against a database with the supabase migrations applied. Skipped when unreachable."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core.modules.cleaning import (
    CleaningPipeline,
    CleaningRun,
    CleaningStep,
    DuplicatePipelineError,
    SqlAlchemyCleaningRunRepository,
    SqlAlchemyPipelineRepository,
    StepType,
)
from core.modules.dataset import (
    Checksum,
    ColumnSchema,
    Dataset,
    DatasetStage,
    DatasetVersion,
    SchemaSnapshot,
    SqlAlchemyDatasetRepository,
    SqlAlchemyDatasetVersionRepository,
    StoragePath,
)
from core.modules.extraction import ExtractionRun, SqlAlchemyExtractionRunRepository
from core.modules.inference import PredictionBatch, SqlAlchemyPredictionBatchRepository
from core.modules.job import Job, JobType, SqlAlchemyJobRepository
from core.modules.model_registry import (
    Model,
    ModelStage,
    ModelVersion,
    SqlAlchemyModelRegistry,
)
from core.modules.source import DuplicateSourceError, Source, SourceType, SqlAlchemySourceRepository
from core.modules.training import Algorithm, SqlAlchemyTrainingJobRepository, TrainingJob
from core.shared.domain.run_status import RunStatus
from core.shared.infrastructure.db import SessionFactory

pytestmark = pytest.mark.integration

NOW = datetime(2026, 1, 1, tzinfo=UTC)


async def test_flow_tables_round_trip_and_single_production_version(
    session_factory: SessionFactory,
) -> None:
    sf = session_factory
    dataset = await SqlAlchemyDatasetRepository(sf).add(
        Dataset(uuid4(), "flow", None, None, NOW, NOW)
    )
    version_id = uuid4()
    version = await SqlAlchemyDatasetVersionRepository(sf).add(
        DatasetVersion(
            version_id,
            dataset.id,
            1,
            DatasetStage.RAW,
            None,
            SchemaSnapshot((ColumnSchema("a", "Int64", False),)),
            1,
            Checksum.of(b"x"),
            StoragePath(f"raw/{dataset.id}/{version_id}.parquet"),
            None,
            NOW,
        )
    )
    job = await SqlAlchemyJobRepository(sf).add(
        Job.queued(
            job_id=uuid4(), job_type=JobType.EXTRACTION, payload={}, created_by=None, now=NOW
        )
    )

    sources = SqlAlchemySourceRepository(sf)
    source = await sources.add(
        Source(uuid4(), "src", SourceType.FILE, {"path": "x.csv"}, "enc", None, NOW, NOW)
    )
    with pytest.raises(DuplicateSourceError):
        await sources.add(Source(uuid4(), "src", SourceType.FILE, {}, None, None, NOW, NOW))
    assert (await sources.get_by_name("src")) == source

    extraction = SqlAlchemyExtractionRunRepository(sf)
    run = await extraction.add(
        ExtractionRun(
            uuid4(),
            source.id,
            dataset.id,
            job.id,
            None,
            RunStatus.QUEUED,
            None,
            None,
            None,
            None,
            None,
            NOW,
            NOW,
        )
    )
    done = await extraction.update(run.start(NOW).succeed(version.id, 1, NOW))
    stored = await extraction.get_by_job_id(job.id)
    assert stored is not None and stored.id == done.id
    assert stored.status is RunStatus.SUCCEEDED and stored.dataset_version_id == version.id

    pipelines = SqlAlchemyPipelineRepository(sf)
    pipeline = await pipelines.add(
        CleaningPipeline(
            uuid4(), "p", dataset.id, (CleaningStep(StepType.DEDUPE, {}),), None, NOW, NOW
        )
    )
    with pytest.raises(DuplicatePipelineError):
        await pipelines.add(CleaningPipeline(uuid4(), "p", dataset.id, (), None, NOW, NOW))
    assert (await pipelines.list(dataset.id)) == [pipeline]
    cleaning = SqlAlchemyCleaningRunRepository(sf)
    crun = await cleaning.add(
        CleaningRun(
            uuid4(),
            pipeline.id,
            version.id,
            None,
            None,
            RunStatus.QUEUED,
            None,
            None,
            None,
            NOW,
            NOW,
        )
    )
    assert (
        await cleaning.update(crun.start(NOW).succeed(version.id, {"passed": True}, NOW))
    ).quality_report == {"passed": True}

    trainings = SqlAlchemyTrainingJobRepository(sf)
    training = await trainings.add(
        TrainingJob(
            uuid4(),
            version.id,
            "a",
            Algorithm.RANDOM_FOREST,
            {"n": 1},
            None,
            RunStatus.QUEUED,
            None,
            None,
            None,
            NOW,
            NOW,
        )
    )
    assert (await trainings.get(training.id)) == training

    registry = SqlAlchemyModelRegistry(sf)
    model = await registry.add_model(Model(uuid4(), "m", None, None, NOW, NOW))
    versions = [
        await registry.add_version(
            ModelVersion(
                uuid4(),
                model.id,
                n,
                ModelStage.STAGING,
                "rf",
                training.id,
                version.id,
                {"a": 1.0},
                f"models/{model.id}/{n}/model.joblib",
                NOW,
                NOW,
            )
        )
        for n in (1, 2)
    ]
    assert await registry.next_version_number(model.id) == 3
    await registry.update_versions([versions[0].with_stage(ModelStage.PRODUCTION, NOW)])
    await registry.update_versions(
        [
            versions[1].with_stage(ModelStage.PRODUCTION, NOW),
            versions[0].with_stage(ModelStage.ARCHIVED, NOW),
        ]
    )
    stages = {v.version: v.stage for v in await registry.list_versions(model.id)}
    assert stages == {1: ModelStage.ARCHIVED, 2: ModelStage.PRODUCTION}

    batches = SqlAlchemyPredictionBatchRepository(sf)
    batch = await batches.add(
        PredictionBatch(
            uuid4(),
            versions[1].id,
            version.id,
            None,
            RunStatus.QUEUED,
            None,
            None,
            None,
            None,
            NOW,
            NOW,
        )
    )
    assert (
        await batches.update(batch.start(NOW).succeed("reports/x.parquet", 3, NOW))
    ).row_count == 3
