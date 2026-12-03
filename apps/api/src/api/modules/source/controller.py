from api.modules.source.schemas import SourceCreateIn, SourceOut
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.source import SourceService, SourceType


async def list_sources(service: SourceService) -> DataResponse[list[SourceOut]]:
    return DataResponse(data=[SourceOut.from_domain(s) for s in await service.list_sources()])


async def create_source(
    service: SourceService, actor: Principal, body: SourceCreateIn
) -> DataResponse[SourceOut]:
    source = await service.create_source(
        actor, body.name, SourceType(body.type), body.config, body.credentials
    )
    return DataResponse(data=SourceOut.from_domain(source))
