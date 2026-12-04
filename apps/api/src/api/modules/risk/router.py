from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse

from api.deps import get_principal, get_risk_service
from api.error_handlers import error_response
from api.modules.risk import controller
from api.modules.risk.schemas import (
    ForecastBatchOut,
    HazardName,
    HazardsOut,
    Ubigeo,
)
from api.schemas import ERROR_RESPONSES, DataResponse, ErrorResponse
from core.modules.risk import (
    HORIZONS_DAYS,
    MAX_UBIGEOS,
    Hazard,
    RiskModelError,
    RiskModelUnavailableError,
    RiskService,
)

router = APIRouter(
    prefix="/risk",
    tags=["risk"],
    dependencies=[Depends(get_principal)],
    responses={
        **ERROR_RESPONSES,
        502: {"model": ErrorResponse, "description": "The risk model answered badly"},
        503: {"model": ErrorResponse, "description": "The risk model is unreachable"},
    },
)

HorizonDays = Annotated[
    int, Query(description="Days ahead: 7, 15 or 30.", json_schema_extra={"enum": [7, 15, 30]})
]
Service = Annotated[RiskService, Depends(get_risk_service)]
Ubigeos = Annotated[
    list[Ubigeo],
    Query(
        min_length=1,
        max_length=MAX_UBIGEOS,
        description="6-digit district codes; repeat the parameter for several.",
    ),
]


@router.get("/forecast", operation_id="getRiskForecast")
async def get_forecast(
    service: Service,
    ubigeo: Ubigeos,
    hazard: HazardName = "rainfall",
    horizon_days: HorizonDays = HORIZONS_DAYS[-1],
) -> DataResponse[ForecastBatchOut]:
    """Probability of the hazard per district over the next 7, 15 or 30 days.

    ``source`` is ``model`` for the deployed model and ``simulated`` while none is configured.
    """
    return await controller.get_forecast(service, ubigeo, Hazard(hazard), horizon_days)


@router.get("/hazards", operation_id="listRiskHazards")
async def list_hazards(service: Service) -> DataResponse[HazardsOut]:
    """The hazards the risk model covers."""
    return controller.list_hazards(service)


def register_risk_error_handlers(app: FastAPI) -> None:
    """Model failures are not the client's fault: 502 for a bad answer, 503 when unreachable."""

    @app.exception_handler(RiskModelError)
    async def on_risk_model_error(_: Request, exc: RiskModelError) -> JSONResponse:
        status = 503 if isinstance(exc, RiskModelUnavailableError) else 502
        return error_response(status, exc.code, exc.message)
