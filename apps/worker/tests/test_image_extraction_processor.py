"""The image_extraction task in Celery eager mode against an in-memory container."""

import asyncio
from uuid import UUID

from core.container import Container
from core.modules.evidence import EvidenceStatus
from core.modules.job import JobStatus
from core.testing import SAMPLE_EXTRACTION, FakeImageDataExtractor, InMemoryObjectStorage
from tests.conftest import ANALYST
from worker.processors.image_extraction_processor import process_image_extraction


def register_document(container: Container) -> tuple[UUID, UUID]:
    async def go() -> tuple[UUID, UUID]:
        signed = await container.evidence_service.request_upload_url(ANALYST, "cuaderno.jpg")
        assert isinstance(container.storage, InMemoryObjectStorage)
        container.storage.objects[signed.path] = b"image"
        doc = await container.evidence_service.register_document(ANALYST, signed.path, "C-1", None)
        assert doc.job_id is not None
        return doc.id, doc.job_id

    return asyncio.run(go())


def test_task_extracts_the_document_data_for_review(container: Container) -> None:
    evidence_id, job_id = register_document(container)
    process_image_extraction.apply(kwargs={"job_id": str(job_id)}).get()
    doc = asyncio.run(container.evidence_service.get(evidence_id))
    assert doc.status is EvidenceStatus.NEEDS_REVIEW and doc.extraction == SAMPLE_EXTRACTION
    job = asyncio.run(container.job_service.get(job_id))
    assert job.status is JobStatus.SUCCEEDED


def test_failed_extraction_marks_job_failed_without_raising_in_the_task(
    container: Container,
) -> None:
    container.evidence_service._extractor = FakeImageDataExtractor(error="unreadable")
    evidence_id, job_id = register_document(container)
    process_image_extraction.apply(kwargs={"job_id": str(job_id)}).get()
    doc = asyncio.run(container.evidence_service.get(evidence_id))
    assert doc.status is EvidenceStatus.FAILED and doc.error == "unreadable"
    job = asyncio.run(container.job_service.get(job_id))
    assert job.status is JobStatus.FAILED and job.error == "unreadable"
