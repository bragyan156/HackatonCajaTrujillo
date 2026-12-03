from typing import Annotated

from fastapi import APIRouter, Depends

from api.deps import get_extraction_service, get_principal
from api.modules.extraction import controller
from api.modules.extraction.schemas import ExtractionRunOut, ExtractionStartIn
from api.modules.job.schemas import JobAcceptedOut
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.extraction import ExtractionService

router = APIRouter(prefix="/extractions", tags=["extractions"], responses=ERROR_RESPONSES)

Extractions = Annotated[ExtractionService, Depends(get_extraction_service)]


@router.get("", operation_id="listExtractions")
async def list_extractions(service: Extractions) -> DataResponse[list[ExtractionRunOut]]:
    return await controller.list_extractions(service)


@router.post("", status_code=202, operation_id="startExtraction")
async def start_extraction(
    body: ExtractionStartIn,
    service: Extractions,
    actor: Annotated[Principal, Depends(get_principal)],
) -> DataResponse[JobAcceptedOut]:
    return await controller.start_extraction(service, actor, body)
