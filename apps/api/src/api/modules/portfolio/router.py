"""The synthetic portfolio and the model's climate outlook, scoped to the caller.

Admins see the configured zone (jefe de zona); analysts and viewers see the demo advisor.
Read only: the data comes from the synthetic portfolio and the stored forecast."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from api.deps import get_portfolio_service, get_principal
from api.modules.portfolio import controller
from api.modules.portfolio.schemas import (
    MonitorOut,
    PortfolioClientOut,
    TrendPointOut,
    WorkspaceOut,
)
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal
from core.modules.portfolio import PortfolioQueryService

router = APIRouter(prefix="/portfolio", tags=["portfolio"], responses=ERROR_RESPONSES)

Service = Annotated[PortfolioQueryService, Depends(get_portfolio_service)]
Caller = Annotated[Principal, Depends(get_principal)]


@router.get("/workspace", operation_id="getPortfolioWorkspace")
async def get_workspace(service: Service, principal: Caller) -> DataResponse[WorkspaceOut]:
    return controller.workspace(service, principal)


@router.get("/clients", operation_id="listPortfolioClients")
async def list_clients(
    service: Service, principal: Caller
) -> DataResponse[list[PortfolioClientOut]]:
    return controller.clients(service, principal)


@router.get("/trend", operation_id="getPortfolioTrend")
async def get_trend(
    service: Service,
    principal: Caller,
    agencia_id: Annotated[str | None, Query(pattern=r"^AG-\d{4}$")] = None,
) -> DataResponse[list[TrendPointOut]]:
    return controller.trend(service, principal, agencia_id)


@router.get("/monitor", operation_id="getPortfolioMonitor")
async def get_monitor(
    service: Service,
    principal: Caller,
    meses: Annotated[int, Query(ge=1, le=6, description="ventana: los próximos N meses")] = 3,
) -> DataResponse[MonitorOut]:
    return controller.monitor(service, principal, meses)
