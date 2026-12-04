from typing import Any

from api.modules.credit_risk.schemas import (
    CreditPageOut,
    ForecastOptionsOut,
    ForecastSummaryOut,
    WindowTotalsOut,
    ZoneDetailOut,
    ZoneOut,
)
from api.schemas import DataResponse
from core.modules.credit_risk import ForecastFilters, ProvisionForecastQueryService


def options(service: ProvisionForecastQueryService) -> DataResponse[ForecastOptionsOut]:
    return DataResponse(data=ForecastOptionsOut.from_domain(service.options()))


def summary(
    service: ProvisionForecastQueryService, filters: ForecastFilters
) -> DataResponse[ForecastSummaryOut]:
    opts, totals = service.summary(filters)
    return DataResponse(
        data=ForecastSummaryOut(
            data_until=opts.data_until,
            generated_at=opts.generated_at,
            max_months=opts.max_months,
            totals=WindowTotalsOut.from_domain(totals),
        )
    )


def zones(
    service: ProvisionForecastQueryService, filters: ForecastFilters
) -> DataResponse[list[ZoneOut]]:
    return DataResponse(data=[ZoneOut.from_domain(z) for z in service.zones(filters)])


def zone(
    service: ProvisionForecastQueryService, ubigeo: str, meses: int
) -> DataResponse[ZoneDetailOut]:
    return DataResponse(data=ZoneDetailOut.from_domain(service.zone(ubigeo, meses)))


def credits(
    service: ProvisionForecastQueryService,
    filters: ForecastFilters,
    order: str,
    limit: int,
    offset: int,
) -> DataResponse[CreditPageOut]:
    page = service.credits(filters, order=order, limit=limit, offset=offset)
    return DataResponse(data=CreditPageOut.from_domain(page))


def models(service: ProvisionForecastQueryService) -> DataResponse[dict[str, Any]]:
    return DataResponse(data=service.model_reports())
