"""Run against local Supabase (`supabase start`, migrations applied). Skipped when unreachable."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core.modules.dataset import (
    Checksum,
    ColumnSchema,
    Dataset,
    DatasetStage,
    DatasetVersion,
    DuplicateDatasetError,
    SchemaSnapshot,
    SqlAlchemyDatasetRepository,
    SqlAlchemyDatasetVersionRepository,
    StoragePath,
)
from core.modules.job import Job, JobStatus, JobType, SqlAlchemyJobRepository
from core.shared.infrastructure.db import SessionFactory

pytestmark = pytest.mark.integration

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def make_dataset(name: str = "ds") -> Dataset:
    return Dataset(uuid4(), name, None, None, NOW, NOW)


async def test_dataset_round_trip_latest_version_and_duplicate_name(
    session_factory: SessionFactory,
) -> None:
    datasets = SqlAlchemyDatasetRepository(session_factory)
    versions = SqlAlchemyDatasetVersionRepository(session_factory)
    dataset = await datasets.add(make_dataset())
    with pytest.raises(DuplicateDatasetError):
        await datasets.add(make_dataset())

    assert await versions.next_version_number(dataset.id) == 1
    version_id = uuid4()
    await versions.add(
        DatasetVersion(
            id=version_id,
            dataset_id=dataset.id,
            version=1,
            stage=DatasetStage.RAW,
            parent_version_id=None,
            schema_snapshot=SchemaSnapshot((ColumnSchema("a", "Int64", False),)),
            row_count=3,
            checksum=Checksum.of(b"x"),
            storage_path=StoragePath(f"raw/{dataset.id}/{version_id}.parquet"),
            quality_report=None,
            created_at=NOW,
        )
    )
    loaded = await datasets.get(dataset.id)
    assert loaded is not None and loaded.latest_version == 1
    (stored,) = await versions.list_for_dataset(dataset.id)
    assert stored.schema_snapshot.columns[0].name == "a" and stored.row_count == 3
    assert await versions.next_version_number(dataset.id) == 2


async def test_job_lifecycle_round_trip(session_factory: SessionFactory) -> None:
    repo = SqlAlchemyJobRepository(session_factory)
    job = await repo.add(
        Job.queued(
            job_id=uuid4(), job_type=JobType.TRAINING, payload={"k": 1}, created_by=None, now=NOW
        )
    )
    done = await repo.update(
        job.start(NOW).with_progress(50, NOW, "half").succeed({"ok": True}, NOW)
    )
    loaded = await repo.get(done.id)
    assert loaded is not None
    assert loaded.status is JobStatus.SUCCEEDED and loaded.logs == ("half",)
    assert [j.id for j in await repo.list(status=JobStatus.SUCCEEDED)] == [job.id]
