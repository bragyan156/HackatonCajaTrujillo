"""Climate-driven provision forecast: the map (districts), the client list and the model reports.

Read only: the worker (``pnpm model:forecast-provisions``) computes every window of 1..6 months
and stores it; these endpoints filter what is stored.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query

from api.deps import get_credit_risk_service
from api.modules.credit_risk import controller
from api.modules.credit_risk.schemas import (
    CreditOrder,
    CreditPageOut,
    ForecastOptionsOut,
    ForecastSummaryOut,
    StateName,
    ZoneDetailOut,
    ZoneOut,
)
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.credit_risk import MAX_WINDOW, ForecastFilters, ProvisionForecastQueryService

router = APIRouter(prefix="/credit-risk", tags=["credit-risk"], responses=ERROR_RESPONSES)

Service = Annotated[ProvisionForecastQueryService, Depends(get_credit_risk_service)]
Months = Annotated[
    int, Query(ge=1, le=MAX_WINDOW, description="ventana: los próximos N meses (1 a 6)")
]
Ubigeo = Annotated[str, Path(pattern=r"^\d{6}$", description="distrito INEI (6 dígitos)")]


def forecast_filters(
    meses: Months = 3,
    estado: Annotated[
        list[StateName] | None, Query(description="estado climático (se puede repetir)")
    ] = None,
    departamento: str | None = None,
    provincia: str | None = None,
    ubigeo: Annotated[str | None, Query(pattern=r"^\d{6}$")] = None,
    asesor_id: str | None = None,
    agencia_id: str | None = None,
    rubro: str | None = None,
    tipo_credito: str | None = None,
    solo_afectados: bool = False,
    solo_con_clientes: bool = False,
) -> ForecastFilters:
    return ForecastFilters(
        meses=meses,
        estados=tuple(estado or ()),
        departamento=departamento,
        provincia=provincia,
        ubigeo=ubigeo,
        asesor_id=asesor_id,
        agencia_id=agencia_id,
        rubro=rubro,
        tipo_credito=tipo_credito,
        solo_afectados=solo_afectados,
        solo_con_clientes=solo_con_clientes,
    )


Filters = Annotated[ForecastFilters, Depends(forecast_filters)]


@router.get("/forecast/options", operation_id="getProvisionForecastOptions")
async def get_options(service: Service) -> DataResponse[ForecastOptionsOut]:
    return controller.options(service)


@router.get("/forecast/summary", operation_id="getProvisionForecastSummary")
async def get_summary(service: Service, filters: Filters) -> DataResponse[ForecastSummaryOut]:
    return controller.summary(service, filters)


@router.get("/forecast/zones", operation_id="listProvisionForecastZones")
async def list_zones(service: Service, filters: Filters) -> DataResponse[list[ZoneOut]]:
    return controller.zones(service, filters)


@router.get("/forecast/zones/{ubigeo}", operation_id="getProvisionForecastZone")
async def get_zone(
    ubigeo: Ubigeo, service: Service, meses: Months = 3
) -> DataResponse[ZoneDetailOut]:
    return controller.zone(service, ubigeo, meses)


@router.get("/forecast/credits", operation_id="listProvisionForecastCredits")
async def list_credits(
    service: Service,
    filters: Filters,
    orden: CreditOrder = "gasto",
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DataResponse[CreditPageOut]:
    return controller.credits(service, filters, orden, limit, offset)


@router.get("/models", operation_id="getCreditRiskModelReports")
async def get_models(service: Service) -> DataResponse[dict[str, Any]]:
    return controller.models(service)
