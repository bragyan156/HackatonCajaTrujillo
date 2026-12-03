from uuid import UUID

from api.modules.dataset.schemas import UploadUrlOut
from api.modules.evidence.schemas import (
    EvidenceCreateIn,
    EvidenceImageUrlOut,
    EvidenceOut,
    EvidenceSummaryOut,
    EvidenceUploadUrlIn,
    ExtractedDataIn,
)
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.evidence import EvidenceKind, EvidenceService
from core.modules.evidence.application.services.evidence_service import IMAGE_URL_TTL_SECONDS


async def request_upload_url(
    service: EvidenceService, actor: Principal, body: EvidenceUploadUrlIn
) -> DataResponse[UploadUrlOut]:
    upload = await service.request_upload_url(actor, body.filename)
    return DataResponse(data=UploadUrlOut.from_domain(upload))


async def create_photo(
    service: EvidenceService, actor: Principal, body: EvidenceCreateIn
) -> DataResponse[EvidenceOut]:
    item = await service.register_photo(
        actor, body.storage_path, body.client_code, body.description
    )
    return DataResponse(data=EvidenceOut.from_domain(item))


async def create_document(
    service: EvidenceService, actor: Principal, body: EvidenceCreateIn
) -> DataResponse[EvidenceOut]:
    item = await service.register_document(
        actor, body.storage_path, body.client_code, body.description
    )
    return DataResponse(data=EvidenceOut.from_domain(item))


async def list_evidence(
    service: EvidenceService, client_code: str | None, kind: EvidenceKind | None
) -> DataResponse[list[EvidenceOut]]:
    items = await service.list(client=client_code, kind=kind)
    return DataResponse(data=[EvidenceOut.from_domain(e) for e in items])


async def get_summary(
    service: EvidenceService, client_code: str | None
) -> DataResponse[EvidenceSummaryOut]:
    summary = await service.summary(client=client_code)
    return DataResponse(data=EvidenceSummaryOut.from_domain(summary))


async def get_evidence(service: EvidenceService, evidence_id: UUID) -> DataResponse[EvidenceOut]:
    return DataResponse(data=EvidenceOut.from_domain(await service.get(evidence_id)))


async def get_image_url(
    service: EvidenceService, evidence_id: UUID
) -> DataResponse[EvidenceImageUrlOut]:
    url = await service.image_url(evidence_id)
    return DataResponse(data=EvidenceImageUrlOut(url=url, expires_in=IMAGE_URL_TTL_SECONDS))


async def correct_extraction(
    service: EvidenceService, actor: Principal, evidence_id: UUID, body: ExtractedDataIn
) -> DataResponse[EvidenceOut]:
    item = await service.correct(actor, evidence_id, body.to_domain())
    return DataResponse(data=EvidenceOut.from_domain(item))


async def confirm(
    service: EvidenceService, actor: Principal, evidence_id: UUID
) -> DataResponse[EvidenceOut]:
    return DataResponse(data=EvidenceOut.from_domain(await service.confirm(actor, evidence_id)))
