"""Run against local Supabase (`supabase start`, migrations applied). Skipped when unreachable."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from core.modules.job import Job, JobStatus, JobType, SqlAlchemyJobRepository
from core.shared.infrastructure.db import SessionFactory

pytestmark = pytest.mark.integration

NOW = datetime(2026, 1, 1, tzinfo=UTC)


async def test_job_lifecycle_round_trip(session_factory: SessionFactory) -> None:
    repo = SqlAlchemyJobRepository(session_factory)
    job = await repo.add(
        Job.queued(
            job_id=uuid4(),
            job_type=JobType.IMAGE_EXTRACTION,
            payload={"k": 1},
            created_by=None,
            now=NOW,
        )
    )
    done = await repo.update(
        job.start(NOW).with_progress(50, NOW, "half").succeed({"ok": True}, NOW)
    )
    loaded = await repo.get(done.id)
    assert loaded is not None
    assert loaded.status is JobStatus.SUCCEEDED and loaded.logs == ("half",)
    assert [j.id for j in await repo.list(status=JobStatus.SUCCEEDED)] == [job.id]
