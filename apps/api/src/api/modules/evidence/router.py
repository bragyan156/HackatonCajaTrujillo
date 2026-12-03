from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from api.deps import get_evidence_service, get_principal
from api.modules.dataset.schemas import UploadUrlOut
from api.modules.evidence import controller
from api.modules.evidence.schemas import (
    EvidenceCreateIn,
    EvidenceImageUrlOut,
    EvidenceKindName,
    EvidenceOut,
    EvidenceSummaryOut,
    EvidenceUploadUrlIn,
    ExtractedDataIn,
)
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.evidence import EvidenceKind, EvidenceService

router = APIRouter(prefix="/evidence", tags=["evidence"], responses=ERROR_RESPONSES)

Service = Annotated[EvidenceService, Depends(get_evidence_service)]
Actor = Annotated[Principal, Depends(get_principal)]
ClientFilter = Annotated[str | None, Query(min_length=1, max_length=64)]


@router.post("/uploads", status_code=201, operation_id="requestEvidenceUploadUrl")
async def request_upload_url(
    body: EvidenceUploadUrlIn, service: Service, actor: Actor
) -> DataResponse[UploadUrlOut]:
    return await controller.request_upload_url(service, actor, body)


@router.post("/photos", status_code=201, operation_id="createPhotoEvidence")
async def create_photo(
    body: EvidenceCreateIn, service: Service, actor: Actor
) -> DataResponse[EvidenceOut]:
    """Option 1: store an uploaded image as visual evidence."""
    return await controller.create_photo(service, actor, body)


@router.post("/documents", status_code=202, operation_id="createDocumentEvidence")
async def create_document(
    body: EvidenceCreateIn, service: Service, actor: Actor
) -> DataResponse[EvidenceOut]:
    """Option 2: register a document image and queue the extraction of its data
    (poll ``/jobs/{job_id}``)."""
    return await controller.create_document(service, actor, body)


@router.get("", operation_id="listEvidence")
async def list_evidence(
    service: Service,
    _: Actor,
    client_code: ClientFilter = None,
    kind: EvidenceKindName | None = None,
) -> DataResponse[list[EvidenceOut]]:
    return await controller.list_evidence(
        service, client_code, EvidenceKind(kind) if kind else None
    )


@router.get("/summary", operation_id="getEvidenceSummary")
async def get_summary(
    service: Service, _: Actor, client_code: ClientFilter = None
) -> DataResponse[EvidenceSummaryOut]:
    """Totals of the confirmed documents, for the manager."""
    return await controller.get_summary(service, client_code)


@router.get("/{evidence_id}", operation_id="getEvidence")
async def get_evidence(evidence_id: UUID, service: Service, _: Actor) -> DataResponse[EvidenceOut]:
    return await controller.get_evidence(service, evidence_id)


@router.get("/{evidence_id}/image-url", operation_id="getEvidenceImageUrl")
async def get_image_url(
    evidence_id: UUID, service: Service, _: Actor
) -> DataResponse[EvidenceImageUrlOut]:
    return await controller.get_image_url(service, evidence_id)


@router.put("/{evidence_id}/extraction", operation_id="correctEvidenceExtraction")
async def correct_extraction(
    evidence_id: UUID, body: ExtractedDataIn, service: Service, actor: Actor
) -> DataResponse[EvidenceOut]:
    return await controller.correct_extraction(service, actor, evidence_id, body)


@router.post("/{evidence_id}/confirm", operation_id="confirmEvidence")
async def confirm(evidence_id: UUID, service: Service, actor: Actor) -> DataResponse[EvidenceOut]:
    return await controller.confirm(service, actor, evidence_id)
