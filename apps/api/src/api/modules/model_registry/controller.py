from uuid import UUID

from api.modules.model_registry.schemas import ModelOut, ModelVersionOut
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.model_registry import ModelRegistryService


async def list_models(service: ModelRegistryService) -> DataResponse[list[ModelOut]]:
    return DataResponse(data=[ModelOut.from_domain(d) for d in await service.list_models()])


async def promote_version(
    service: ModelRegistryService, actor: Principal, model_id: UUID, version: int
) -> DataResponse[ModelVersionOut]:
    promoted = await service.promote(actor, model_id, version)
    return DataResponse(data=ModelVersionOut.from_domain(promoted))


async def archive_version(
    service: ModelRegistryService, actor: Principal, model_id: UUID, version: int
) -> DataResponse[ModelVersionOut]:
    archived = await service.archive(actor, model_id, version)
    return DataResponse(data=ModelVersionOut.from_domain(archived))
