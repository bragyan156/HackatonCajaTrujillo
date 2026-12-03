from typing import Annotated

from fastapi import APIRouter, Depends

from api.deps import get_principal, get_source_service
from api.modules.source import controller
from api.modules.source.schemas import SourceCreateIn, SourceOut
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.source import SourceService

router = APIRouter(prefix="/sources", tags=["sources"], responses=ERROR_RESPONSES)

Sources = Annotated[SourceService, Depends(get_source_service)]


@router.get("", operation_id="listSources")
async def list_sources(service: Sources) -> DataResponse[list[SourceOut]]:
    return await controller.list_sources(service)


@router.post("", status_code=201, operation_id="createSource")
async def create_source(
    body: SourceCreateIn, service: Sources, actor: Annotated[Principal, Depends(get_principal)]
) -> DataResponse[SourceOut]:
    return await controller.create_source(service, actor, body)
