from dataclasses import replace
from decimal import Decimal
from uuid import UUID

import pytest

from core.container import Container, register_inline_job_handlers
from core.modules.auth.domain.entities import Principal
from core.modules.evidence import (
    MAX_IMAGE_BYTES,
    EvidenceKind,
    EvidencePathInUseError,
    EvidenceStatus,
    InvalidEvidenceTransitionError,
)
from core.modules.job.domain.entities import JobStatus, JobType
from core.shared.domain.errors import ForbiddenError, NotFoundError, ValidationError
from core.testing import SAMPLE_EXTRACTION, FakeImageDataExtractor, InMemoryObjectStorage


async def upload(container: Container, actor: Principal, name: str = "foto.jpg") -> str:
    signed = await container.evidence_service.request_upload_url(actor, name)
    assert isinstance(container.storage, InMemoryObjectStorage)
    container.storage.objects[signed.path] = b"image-bytes"
    return signed.path


async def test_upload_url_is_for_writers_and_images_only(
    container: Container, analyst: Principal, viewer: Principal
) -> None:
    signed = await container.evidence_service.request_upload_url(analyst, "boleta.PNG")
    assert signed.path.startswith("evidence/uploads/") and signed.path.endswith(".png")
    with pytest.raises(ValidationError):
        await container.evidence_service.request_upload_url(analyst, "boleta.pdf")
    with pytest.raises(ForbiddenError):
        await container.evidence_service.request_upload_url(viewer, "foto.jpg")


async def test_register_photo_stores_it_without_a_job(
    container: Container, analyst: Principal
) -> None:
    path = await upload(container, analyst)
    item = await container.evidence_service.register_photo(analyst, path, " C-1 ", "Fachada")
    assert item.kind is EvidenceKind.PHOTO and item.status is EvidenceStatus.STORED
    assert item.client_code == "C-1" and item.job_id is None
    assert await container.job_service.list() == []
    assert await container.evidence_service.list(client="C-1") == [item]


async def test_register_rejects_missing_reused_or_foreign_uploads(
    container: Container, analyst: Principal, viewer: Principal
) -> None:
    service = container.evidence_service
    with pytest.raises(NotFoundError):
        await service.register_photo(analyst, f"evidence/uploads/{UUID(int=9)}.jpg", "C", None)
    with pytest.raises(ValidationError):
        await service.register_photo(analyst, "raw/a/uploads/b.csv", "C", None)
    path = await upload(container, analyst)
    with pytest.raises(ForbiddenError):
        await service.register_document(viewer, path, "C", None)
    await service.register_photo(analyst, path, "C", None)
    with pytest.raises(EvidencePathInUseError):
        await service.register_document(analyst, path, "C", None)


async def test_register_document_queues_an_extraction_job_and_extracts_nothing(
    container: Container, analyst: Principal
) -> None:
    path = await upload(container, analyst, "cuaderno.webp")
    doc = await container.evidence_service.register_document(analyst, path, "C-1", None)
    assert doc.kind is EvidenceKind.DOCUMENT and doc.status is EvidenceStatus.QUEUED
    assert doc.job_id is not None and doc.extraction is None
    job = await container.job_service.get(doc.job_id)
    assert job.type is JobType.IMAGE_EXTRACTION and job.status is JobStatus.QUEUED
    assert job.payload == {"evidence_id": str(doc.id)}


async def test_execute_extraction_stores_data_for_review(
    container: Container, analyst: Principal
) -> None:
    path = await upload(container, analyst, "cuaderno.webp")
    doc = await container.evidence_service.register_document(analyst, path, "C-1", None)
    assert doc.job_id is not None
    await container.evidence_service.execute_extraction(doc.job_id)

    done = await container.evidence_service.get(doc.id)
    assert done.status is EvidenceStatus.NEEDS_REVIEW and done.extraction == SAMPLE_EXTRACTION
    assert isinstance(container.image_extractor, FakeImageDataExtractor)
    assert container.image_extractor.calls == [(b"image-bytes", "image/webp")]
    job = await container.job_service.get(doc.job_id)
    assert job.status is JobStatus.SUCCEEDED
    assert job.result == {"evidence_id": str(doc.id), "entry_count": 3}


async def test_inline_queue_with_handlers_extracts_during_registration(
    container: Container, analyst: Principal
) -> None:
    register_inline_job_handlers(container)
    path = await upload(container, analyst, "cuaderno.webp")
    doc = await container.evidence_service.register_document(analyst, path, "C-1", None)

    assert doc.status is EvidenceStatus.NEEDS_REVIEW and doc.extraction == SAMPLE_EXTRACTION
    assert container.image_extractor.calls == [(b"image-bytes", "image/webp")]  # type: ignore[attr-defined]
    assert doc.job_id is not None
    job = await container.job_service.get(doc.job_id)
    assert job.status is JobStatus.SUCCEEDED
    assert job.result == {"evidence_id": str(doc.id), "entry_count": 3}


async def test_extraction_failures_are_recorded_on_evidence_and_job(
    container: Container, analyst: Principal
) -> None:
    container.image_extractor.error = "The file is not a readable image"  # type: ignore[attr-defined]
    path = await upload(container, analyst)
    doc = await container.evidence_service.register_document(analyst, path, "C-1", None)
    assert doc.job_id is not None
    await container.evidence_service.execute_extraction(doc.job_id)
    failed = await container.evidence_service.get(doc.id)
    assert failed.status is EvidenceStatus.FAILED
    assert failed.error == "The file is not a readable image"
    job = await container.job_service.get(doc.job_id)
    assert job.status is JobStatus.FAILED and job.error == failed.error


async def test_images_over_10_mb_are_not_sent_to_the_extractor(
    container: Container, analyst: Principal
) -> None:
    path = await upload(container, analyst)
    container.storage.objects[path] = b"x" * (MAX_IMAGE_BYTES + 1)  # type: ignore[attr-defined]
    doc = await container.evidence_service.register_document(analyst, path, "C-1", None)
    assert doc.job_id is not None
    await container.evidence_service.execute_extraction(doc.job_id)
    failed = await container.evidence_service.get(doc.id)
    assert (
        failed.status is EvidenceStatus.FAILED and failed.error == "The image is larger than 10 MB"
    )
    assert container.image_extractor.calls == []  # type: ignore[attr-defined]


async def test_review_correct_confirm_and_summary(
    container: Container, analyst: Principal, viewer: Principal
) -> None:
    service = container.evidence_service
    doc = await service.register_document(analyst, await upload(container, analyst), "C-1", None)
    other = await service.register_document(analyst, await upload(container, analyst), "C-2", None)
    for item in (doc, other):
        assert item.job_id is not None
        await service.execute_extraction(item.job_id)

    fixed = replace(SAMPLE_EXTRACTION, entries=SAMPLE_EXTRACTION.entries[:1], warnings=())
    with pytest.raises(ForbiddenError):
        await service.correct(viewer, doc.id, fixed)
    corrected = await service.correct(analyst, doc.id, fixed)
    assert corrected.extraction == fixed and corrected.reviewed_by == analyst.user_id
    with pytest.raises(ForbiddenError):
        await service.confirm(viewer, doc.id)
    assert (await service.confirm(analyst, doc.id)).status is EvidenceStatus.CONFIRMED
    with pytest.raises(InvalidEvidenceTransitionError):
        await service.confirm(analyst, doc.id)

    mine = await service.summary(client="C-1")
    assert mine.confirmed_documents == 1 and mine.income_total == Decimal("120.50")
    everyone = await service.summary()
    assert everyone.confirmed_documents == 1 and everyone.pending_review == 1


async def test_image_url_is_a_short_lived_signed_url(
    container: Container, analyst: Principal
) -> None:
    path = await upload(container, analyst)
    item = await container.evidence_service.register_photo(analyst, path, "C-1", None)
    url = await container.evidence_service.image_url(item.id)
    assert url == f"http://storage.test/object/{path}?expires_in=600"
    with pytest.raises(NotFoundError):
        await container.evidence_service.image_url(UUID(int=404))
