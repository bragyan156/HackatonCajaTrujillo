from api.modules.portfolio.schemas import (
    MonitorOut,
    PortfolioClientOut,
    TrendPointOut,
    WorkspaceOut,
)
from api.schemas import DataResponse
from core.modules.auth import Principal
from core.modules.portfolio import PortfolioQueryService


def workspace(service: PortfolioQueryService, principal: Principal) -> DataResponse[WorkspaceOut]:
    return DataResponse(
        data=WorkspaceOut.from_domain(
            service.workspace(principal.role.value, str(principal.user_id))
        )
    )


def clients(
    service: PortfolioQueryService, principal: Principal
) -> DataResponse[list[PortfolioClientOut]]:
    return DataResponse(
        data=[
            PortfolioClientOut.from_domain(c)
            for c in service.clients(principal.role.value, str(principal.user_id))
        ]
    )


def trend(
    service: PortfolioQueryService, principal: Principal, agencia_id: str | None
) -> DataResponse[list[TrendPointOut]]:
    points = service.trend(principal.role.value, agencia_id, str(principal.user_id))
    return DataResponse(data=[TrendPointOut.from_domain(p) for p in points])


def monitor(
    service: PortfolioQueryService, principal: Principal, meses: int
) -> DataResponse[MonitorOut]:
    return DataResponse(
        data=MonitorOut.from_domain(
            service.monitor(principal.role.value, meses, str(principal.user_id))
        )
    )
