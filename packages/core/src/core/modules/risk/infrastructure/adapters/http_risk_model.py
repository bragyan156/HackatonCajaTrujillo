"""``RiskModelPort`` over the external model HTTP API (docs/contracts/risk-model-api.md)."""

from datetime import date, datetime
from typing import Any

import httpx
from pydantic import BaseModel, Field
from pydantic import ValidationError as PydanticValidationError

from core.modules.risk.domain.errors import (
    HazardNotSupportedError,
    RiskModelError,
    RiskModelUnavailableError,
)
from core.modules.risk.domain.value_objects import (
    Confidence,
    ForecastBatch,
    Hazard,
    RiskForecast,
    SeriesPoint,
)

FORECAST_PATH = "/v1/forecast"


class _Point(BaseModel):
    date: date
    probability: float = Field(ge=0, le=1)


class _Forecast(BaseModel):
    ubigeo: str
    probability: float = Field(ge=0, le=1)
    window_start: date
    window_end: date
    confidence: Confidence
    signals: list[str] = []
    series: list[_Point] = []


class _Response(BaseModel):
    model_version: str = Field(min_length=1)
    generated_at: datetime
    forecasts: list[_Forecast]


class HttpRiskModel:
    """Asks the deployed model for forecasts. Model 1 covers rainfall only by default."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str | None,
        timeout: float,
        hazards: frozenset[Hazard] = frozenset({Hazard.RAINFALL}),
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._url = base_url.strip().rstrip("/") + FORECAST_PATH
        self._api_key = api_key
        self._timeout = timeout
        self._hazards = hazards
        self._client = client

    def supported_hazards(self) -> frozenset[Hazard]:
        return self._hazards

    async def forecast(
        self, ubigeos: list[str], hazard: Hazard, horizon_days: int, as_of: date
    ) -> ForecastBatch:
        body = {
            "ubigeos": ubigeos,
            "hazard": hazard.value,
            "horizon_days": horizon_days,
            "as_of": as_of.isoformat(),
        }
        data = await self._post(body, hazard)
        try:
            reply = _Response.model_validate(data)
        except PydanticValidationError as exc:
            raise RiskModelError("The risk model returned data in an unexpected shape") from exc
        by_code = {f.ubigeo: f for f in reply.forecasts}
        missing = [code for code in ubigeos if code not in by_code]
        if missing:
            raise RiskModelError("The risk model returned no forecast for: " + ", ".join(missing))
        return ForecastBatch(
            hazard=hazard,
            horizon_days=horizon_days,
            generated_at=reply.generated_at,
            model_version=reply.model_version,
            source="model",
            forecasts=[self._forecast(by_code[code], reply.model_version) for code in ubigeos],
        )

    @staticmethod
    def _forecast(item: _Forecast, model_version: str) -> RiskForecast:
        return RiskForecast(
            ubigeo=item.ubigeo,
            probability=item.probability,
            window_start=item.window_start,
            window_end=item.window_end,
            confidence=item.confidence,
            signals=list(item.signals),
            series=[SeriesPoint(date=p.date, probability=p.probability) for p in item.series],
            model_version=model_version,
        )

    async def _post(self, body: dict[str, Any], hazard: Hazard) -> Any:
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        try:
            if self._client is not None:
                response = await self._client.post(
                    self._url, json=body, headers=headers, timeout=self._timeout
                )
            else:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    response = await client.post(self._url, json=body, headers=headers)
        except httpx.TimeoutException as exc:
            raise RiskModelUnavailableError("The risk model timed out") from exc
        except httpx.HTTPError as exc:
            raise RiskModelUnavailableError("Could not reach the risk model") from exc
        status = response.status_code
        if status in (401, 403):
            raise RiskModelError("The risk model API key was rejected")
        if status in (404, 422):
            raise HazardNotSupportedError(hazard.value)
        if status == 429:
            raise RiskModelUnavailableError("The risk model is rate limited; retry later")
        if status >= 400:
            raise RiskModelError(f"The risk model failed ({status})")
        try:
            return response.json()
        except ValueError as exc:
            raise RiskModelError("The risk model returned data in an unexpected shape") from exc
