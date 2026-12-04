from api.modules.risk.schemas import ForecastBatchOut, HazardsOut
from api.schemas import DataResponse
from core.modules.risk import Hazard, RiskService


async def get_forecast(
    service: RiskService, ubigeos: list[str], hazard: Hazard, horizon_days: int
) -> DataResponse[ForecastBatchOut]:
    batch = await service.forecast(ubigeos, hazard, horizon_days)
    return DataResponse(data=ForecastBatchOut.from_domain(batch))


def list_hazards(service: RiskService) -> DataResponse[HazardsOut]:
    return DataResponse(data=HazardsOut.from_domain(service.supported_hazards()))
