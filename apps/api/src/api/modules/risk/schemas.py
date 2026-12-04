from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from core.modules.risk import ForecastBatch, Hazard, RiskForecast, SeriesPoint

HazardName = Literal["rainfall", "flood", "wind"]
ConfidenceName = Literal["high", "medium", "low"]
SourceName = Literal["model", "simulated"]
Ubigeo = Annotated[str, StringConstraints(pattern=r"^\d{6}$")]


class SeriesPointOut(BaseModel):
    date: date
    probability: float

    @classmethod
    def from_domain(cls, point: SeriesPoint) -> "SeriesPointOut":
        return cls(date=point.date, probability=point.probability)


class RiskForecastOut(BaseModel):
    ubigeo: str
    probability: float
    window_start: date
    window_end: date
    confidence: ConfidenceName
    signals: list[str]
    series: list[SeriesPointOut]

    @classmethod
    def from_domain(cls, forecast: RiskForecast) -> "RiskForecastOut":
        return cls(
            ubigeo=forecast.ubigeo,
            probability=forecast.probability,
            window_start=forecast.window_start,
            window_end=forecast.window_end,
            confidence=forecast.confidence.value,
            signals=forecast.signals,
            series=[SeriesPointOut.from_domain(p) for p in forecast.series],
        )


class ForecastBatchOut(BaseModel):
    hazard: HazardName
    horizon_days: int
    generated_at: datetime
    model_version: str
    source: SourceName
    forecasts: list[RiskForecastOut]

    @classmethod
    def from_domain(cls, batch: ForecastBatch) -> "ForecastBatchOut":
        return cls(
            hazard=batch.hazard.value,
            horizon_days=batch.horizon_days,
            generated_at=batch.generated_at,
            model_version=batch.model_version,
            source=batch.source,
            forecasts=[RiskForecastOut.from_domain(f) for f in batch.forecasts],
        )


class HazardsOut(BaseModel):
    hazards: list[HazardName]

    @classmethod
    def from_domain(cls, hazards: frozenset[Hazard]) -> "HazardsOut":
        return cls(hazards=[h.value for h in Hazard if h in hazards])
