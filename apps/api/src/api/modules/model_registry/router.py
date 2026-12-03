from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from api.deps import get_model_registry_service, get_principal
from api.modules.model_registry import controller
from api.modules.model_registry.schemas import ModelOut, ModelVersionOut
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.model_registry import ModelRegistryService

router = APIRouter(prefix="/models", tags=["models"], responses=ERROR_RESPONSES)

Registry = Annotated[ModelRegistryService, Depends(get_model_registry_service)]
Actor = Annotated[Principal, Depends(get_principal)]


@router.get("", operation_id="listModels")
async def list_models(service: Registry) -> DataResponse[list[ModelOut]]:
    return await controller.list_models(service)


@router.post("/{model_id}/versions/{version}/promote", operation_id="promoteModelVersion")
async def promote_version(
    model_id: UUID, version: int, service: Registry, actor: Actor
) -> DataResponse[ModelVersionOut]:
    return await controller.promote_version(service, actor, model_id, version)


@router.post("/{model_id}/versions/{version}/archive", operation_id="archiveModelVersion")
async def archive_version(
    model_id: UUID, version: int, service: Registry, actor: Actor
) -> DataResponse[ModelVersionOut]:
    return await controller.archive_version(service, actor, model_id, version)
