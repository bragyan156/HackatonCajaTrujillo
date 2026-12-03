"""Run against a database with the supabase migrations applied. Skipped when unreachable."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from core.modules.evidence import (
    Evidence,
    EvidenceKind,
    EvidencePath,
    EvidenceStatus,
    ImageFile,
    SqlAlchemyEvidenceRepository,
)
from core.modules.job import Job, JobType, SqlAlchemyJobRepository
from core.shared.infrastructure.db import SessionFactory
from core.testing import SAMPLE_EXTRACTION

pytestmark = pytest.mark.integration

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def new_path(ext: str = "jpg") -> EvidencePath:
    return EvidencePath.upload(uuid4(), ImageFile.from_filename(f"x.{ext}"))


async def test_evidence_round_trips_with_its_extraction(session_factory: SessionFactory) -> None:
    repo = SqlAlchemyEvidenceRepository(session_factory)
    jobs = SqlAlchemyJobRepository(session_factory)
    job = await jobs.add(
        Job.queued(
            job_id=uuid4(), job_type=JobType.IMAGE_EXTRACTION, payload={}, created_by=None, now=NOW
        )
    )
    photo = await repo.add(
        Evidence.photo(
            evidence_id=uuid4(),
            client_code="C-1",
            description="Fachada",
            storage_path=new_path(),
            created_by=None,
            now=NOW,
        )  # fmt: skip
    )
    doc = await repo.add(
        Evidence.document(
            evidence_id=uuid4(),
            client_code="C-2",
            description=None,
            storage_path=new_path("png"),
            job_id=job.id,
            created_by=None,
            now=NOW,
        )  # fmt: skip
    )
    assert await repo.get(photo.id) == photo
    assert await repo.get_by_job_id(job.id) == doc
    assert await repo.path_in_use(photo.storage_path.value)
    assert not await repo.path_in_use(new_path().value)

    reviewed = doc.start_extraction(NOW).extracted(SAMPLE_EXTRACTION, NOW)
    await repo.update(reviewed)
    stored = await repo.get(doc.id)
    assert stored is not None and stored.status is EvidenceStatus.NEEDS_REVIEW
    assert stored.extraction == SAMPLE_EXTRACTION

    assert [e.id for e in await repo.list(client_code="C-2")] == [doc.id]
    assert [e.id for e in await repo.list(kind=EvidenceKind.PHOTO)] == [photo.id]
    assert {e.id for e in await repo.list()} == {photo.id, doc.id}


async def test_the_schema_rejects_a_reused_image_path(session_factory: SessionFactory) -> None:
    repo = SqlAlchemyEvidenceRepository(session_factory)
    path = new_path()
    await repo.add(
        Evidence.photo(
            evidence_id=uuid4(),
            client_code="C",
            description=None,
            storage_path=path,
            created_by=None,
            now=NOW,
        )  # fmt: skip
    )
    with pytest.raises(IntegrityError):
        await repo.add(
            Evidence.photo(
                evidence_id=uuid4(),
                client_code="C",
                description=None,
                storage_path=path,
                created_by=None,
                now=NOW,
            )  # fmt: skip
        )
