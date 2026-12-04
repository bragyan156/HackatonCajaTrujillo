from typing import Any

from core.modules.credit_risk.application.ports import ForecastReaderPort, ModelReportPort
from core.modules.credit_risk.domain.entities import WindowTotals, ZoneForecast
from core.modules.credit_risk.domain.query import (
    CreditPage,
    ForecastFilters,
    ForecastOptions,
    ZoneDetail,
    credit_page,
    forecast_options,
    select_zones,
    window_totals,
    zone_detail,
)


class ProvisionForecastQueryService:
    """What the map and the client list read: the latest stored forecast, filtered.

    Nothing is predicted here; ``ProvisionForecastService`` (worker) computed every window."""

    def __init__(self, reader: ForecastReaderPort, reports: ModelReportPort) -> None:
        self._reader = reader
        self._reports = reports

    def options(self) -> ForecastOptions:
        return forecast_options(self._reader.latest())

    def summary(self, filters: ForecastFilters) -> tuple[ForecastOptions, WindowTotals]:
        run = self._reader.latest()
        return forecast_options(run), window_totals(run, filters)

    def zones(self, filters: ForecastFilters) -> list[ZoneForecast]:
        return select_zones(self._reader.latest(), filters)

    def zone(self, ubigeo: str, meses: int) -> ZoneDetail:
        return zone_detail(self._reader.latest(), ubigeo, meses)

    def credits(
        self, filters: ForecastFilters, *, order: str = "gasto", limit: int = 50, offset: int = 0
    ) -> CreditPage:
        return credit_page(self._reader.latest(), filters, order=order, limit=limit, offset=offset)

    def model_reports(self) -> dict[str, Any]:
        return self._reports.reports()
