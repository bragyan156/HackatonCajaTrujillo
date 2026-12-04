import re
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Literal

from core.shared.domain.errors import ValidationError

HORIZONS_DAYS: tuple[int, ...] = (7, 15, 30)
"""Prediction horizons the platform asks the model for."""

MAX_UBIGEOS = 50
UBIGEO_PATTERN = re.compile(r"^\d{6}$")

ForecastSource = Literal["model", "simulated"]


class Hazard(StrEnum):
    """What is being predicted. The UI calls them lluvias, inundacion and viento."""

    RAINFALL = "rainfall"
    FLOOD = "flood"
    WIND = "wind"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True, slots=True)
class SeriesPoint:
    date: date
    probability: float


@dataclass(frozen=True, slots=True)
class RiskForecast:
    """The model's answer for one district (``ubigeo``)."""

    ubigeo: str
    probability: float
    window_start: date
    window_end: date
    confidence: Confidence
    signals: list[str]
    series: list[SeriesPoint]
    model_version: str


@dataclass(frozen=True, slots=True)
class ForecastBatch:
    hazard: Hazard
    horizon_days: int
    generated_at: datetime
    model_version: str
    source: ForecastSource
    forecasts: list[RiskForecast]


def parse_hazard(value: str) -> Hazard:
    try:
        return Hazard(value)
    except ValueError:
        names = ", ".join(h.value for h in Hazard)
        raise ValidationError(f"Unknown hazard {value!r}; use one of: {names}") from None


def validate_horizon(horizon_days: int) -> int:
    if horizon_days not in HORIZONS_DAYS:
        allowed = ", ".join(str(h) for h in HORIZONS_DAYS)
        raise ValidationError(f"horizon_days must be one of: {allowed}")
    return horizon_days


def validate_ubigeos(ubigeos: list[str]) -> list[str]:
    """Checks the codes and drops repeats, keeping the caller's order."""
    unique = list(dict.fromkeys(ubigeos))
    if not unique:
        raise ValidationError("Send at least one ubigeo")
    if len(unique) > MAX_UBIGEOS:
        raise ValidationError(f"Send at most {MAX_UBIGEOS} ubigeos per request")
    for code in unique:
        if not UBIGEO_PATTERN.fullmatch(code):
            raise ValidationError(f"Invalid ubigeo {code!r}: it must be 6 digits")
    return unique
