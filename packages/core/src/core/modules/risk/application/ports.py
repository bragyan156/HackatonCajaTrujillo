from datetime import date
from typing import Protocol

from core.modules.risk.domain.value_objects import ForecastBatch, Hazard


class RiskModelPort(Protocol):
    """The climate-risk model, deployed and run outside the platform."""

    def supported_hazards(self) -> frozenset[Hazard]: ...

    async def forecast(
        self, ubigeos: list[str], hazard: Hazard, horizon_days: int, as_of: date
    ) -> ForecastBatch: ...
