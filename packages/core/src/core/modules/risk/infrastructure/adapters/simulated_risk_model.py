"""``RiskModelPort`` with deterministic synthetic forecasts, used while no model is deployed."""

import hashlib
import math
from datetime import UTC, date, datetime, timedelta

from core.modules.risk.domain.value_objects import (
    Confidence,
    ForecastBatch,
    Hazard,
    RiskForecast,
    SeriesPoint,
)

MODEL_VERSION = "simulated"

# Base probability at 30 days for the demo districts (Virú, Chepén, Trujillo, Chiclayo,
# La Esperanza), by hazard. Any other district gets a stable value derived from its code.
_BASE: dict[str, dict[Hazard, float]] = {
    "131201": {Hazard.RAINFALL: 0.82, Hazard.FLOOD: 0.76, Hazard.WIND: 0.35},
    "130401": {Hazard.RAINFALL: 0.68, Hazard.FLOOD: 0.61, Hazard.WIND: 0.28},
    "130101": {Hazard.RAINFALL: 0.47, Hazard.FLOOD: 0.39, Hazard.WIND: 0.31},
    "140101": {Hazard.RAINFALL: 0.58, Hazard.FLOOD: 0.5, Hazard.WIND: 0.44},
    "130105": {Hazard.RAINFALL: 0.34, Hazard.FLOOD: 0.27, Hazard.WIND: 0.22},
}

_FACTOR = {7: 0.45, 15: 0.7, 30: 1.0}
_START_DAY = {7: 3, 15: 8, 30: 17}
_DURATION_DAYS = {7: 3, 15: 5, 30: 8}
_CONFIDENCE = {7: Confidence.HIGH, 15: Confidence.MEDIUM, 30: Confidence.LOW}

_SIGNALS = {
    Hazard.RAINFALL: [
        "Acumulado previsto sobre el percentil 90 histórico",
        "Suelo con humedad por encima de lo normal",
        "Antecedente de lluvias intensas en el mismo mes",
    ],
    Hazard.FLOOD: [
        "Caudal de ríos por encima del umbral de alerta",
        "Drenaje limitado en zonas bajas",
        "Antecedente de desborde en el corredor",
    ],
    Hazard.WIND: [
        "Ráfagas previstas sobre el umbral operativo",
        "Cartera con estructuras ligeras",
        "Antecedente de interrupciones por viento",
    ],
}


def _base_probability(ubigeo: str, hazard: Hazard) -> float:
    known = _BASE.get(ubigeo)
    if known is not None:
        return known[hazard]
    digest = hashlib.sha256(f"{ubigeo}:{hazard.value}".encode()).digest()
    return 0.15 + (int.from_bytes(digest[:4], "big") % 56) / 100


def _round(value: float) -> float:
    return round(value * 100) / 100


class SimulatedRiskModel:
    """Same shape and behaviour as the demo predictions the web used to compute itself."""

    def supported_hazards(self) -> frozenset[Hazard]:
        return frozenset(Hazard)

    async def forecast(
        self, ubigeos: list[str], hazard: Hazard, horizon_days: int, as_of: date
    ) -> ForecastBatch:
        return ForecastBatch(
            hazard=hazard,
            horizon_days=horizon_days,
            generated_at=datetime(as_of.year, as_of.month, as_of.day, tzinfo=UTC),
            model_version=MODEL_VERSION,
            source="simulated",
            forecasts=[self._one(code, hazard, horizon_days, as_of) for code in ubigeos],
        )

    @staticmethod
    def _one(ubigeo: str, hazard: Hazard, horizon: int, as_of: date) -> RiskForecast:
        offset = int(ubigeo[-1]) % 3
        probability = _round(_base_probability(ubigeo, hazard) * _FACTOR[horizon])
        start_day = _START_DAY[horizon] + offset
        duration = _DURATION_DAYS[horizon]
        peak = start_day + duration / 2
        width = duration * 0.9
        series = [
            SeriesPoint(
                date=as_of + timedelta(days=day),
                probability=_round(probability * math.exp(-((day - peak) ** 2) / (2 * width**2))),
            )
            for day in range(1, horizon + 1)
        ]
        return RiskForecast(
            ubigeo=ubigeo,
            probability=probability,
            window_start=as_of + timedelta(days=start_day),
            window_end=as_of + timedelta(days=start_day + duration),
            confidence=_CONFIDENCE[horizon],
            signals=list(_SIGNALS[hazard]),
            series=series,
            model_version=MODEL_VERSION,
        )
