"""Risk module: climate-risk forecasts per district, served by an externally deployed model.

The platform does not train or run the model: ``HttpRiskModel`` calls it over HTTP, and
``SimulatedRiskModel`` stands in until its URL is configured. Public API only.
"""

from core.modules.risk.application.ports import RiskModelPort
from core.modules.risk.application.services import RiskService
from core.modules.risk.domain.errors import (
    HazardNotSupportedError,
    RiskModelError,
    RiskModelUnavailableError,
)
from core.modules.risk.domain.value_objects import (
    HORIZONS_DAYS,
    MAX_UBIGEOS,
    Confidence,
    ForecastBatch,
    ForecastSource,
    Hazard,
    RiskForecast,
    SeriesPoint,
)
from core.modules.risk.infrastructure.adapters import HttpRiskModel, SimulatedRiskModel

__all__ = [
    "HORIZONS_DAYS",
    "MAX_UBIGEOS",
    "Confidence",
    "ForecastBatch",
    "ForecastSource",
    "Hazard",
    "HazardNotSupportedError",
    "HttpRiskModel",
    "RiskForecast",
    "RiskModelError",
    "RiskModelPort",
    "RiskModelUnavailableError",
    "RiskService",
    "SeriesPoint",
    "SimulatedRiskModel",
]
