from dataclasses import replace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from core.modules.risk.application.ports import RiskModelPort
from core.modules.risk.domain.errors import HazardNotSupportedError
from core.modules.risk.domain.value_objects import (
    ForecastBatch,
    Hazard,
    parse_hazard,
    validate_horizon,
    validate_ubigeos,
)
from core.shared.application.ports import ClockPort

# Forecast days are calendar days in Peru, where the agencies are.
REFERENCE_TZ = ZoneInfo("America/Lima")

_Key = tuple[Hazard, int, frozenset[str], str]


class RiskService:
    """Validates the request, asks the model and remembers the answer for a short time.

    Nothing is stored: the cache is in memory and per process.
    """

    def __init__(self, model: RiskModelPort, clock: ClockPort, *, cache_seconds: int = 300) -> None:
        self._model = model
        self._clock = clock
        self._ttl = timedelta(seconds=max(0, cache_seconds))
        self._cache: dict[_Key, tuple[datetime, ForecastBatch]] = {}

    def supported_hazards(self) -> frozenset[Hazard]:
        return self._model.supported_hazards()

    async def forecast(
        self, ubigeos: list[str], hazard: Hazard, horizon_days: int
    ) -> ForecastBatch:
        hazard = parse_hazard(hazard)
        horizon = validate_horizon(horizon_days)
        codes = validate_ubigeos(ubigeos)
        if hazard not in self._model.supported_hazards():
            raise HazardNotSupportedError(hazard.value)
        now = self._clock.now()
        as_of = now.astimezone(REFERENCE_TZ).date()
        key: _Key = (hazard, horizon, frozenset(codes), as_of.isoformat())
        cached = self._cache.get(key)
        if cached is not None and cached[0] > now:
            return self._ordered(cached[1], codes)
        batch = await self._model.forecast(codes, hazard, horizon, as_of)
        if self._ttl:
            self._evict(now)
            self._cache[key] = (now + self._ttl, batch)
        return self._ordered(batch, codes)

    def _evict(self, now: datetime) -> None:
        for key in [k for k, (expires, _) in self._cache.items() if expires <= now]:
            del self._cache[key]

    @staticmethod
    def _ordered(batch: ForecastBatch, codes: list[str]) -> ForecastBatch:
        by_code = {f.ubigeo: f for f in batch.forecasts}
        return replace(batch, forecasts=[by_code[c] for c in codes if c in by_code])
