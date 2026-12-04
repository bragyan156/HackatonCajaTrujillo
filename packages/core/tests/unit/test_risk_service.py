from datetime import UTC, date, datetime, timedelta

import pytest

from core.modules.risk import (
    ForecastBatch,
    Hazard,
    HazardNotSupportedError,
    RiskModelError,
    RiskService,
    SimulatedRiskModel,
)
from core.shared.domain.errors import ValidationError
from core.testing import FixedClock

AS_OF = date(2026, 12, 3)


class CountingModel:
    """Wraps the simulated model and counts the calls that reach it."""

    def __init__(self, hazards: frozenset[Hazard] | None = None) -> None:
        self.inner = SimulatedRiskModel()
        self.calls = 0
        self.failing = False
        self._hazards = hazards

    def supported_hazards(self) -> frozenset[Hazard]:
        return self._hazards if self._hazards is not None else self.inner.supported_hazards()

    async def forecast(
        self, ubigeos: list[str], hazard: Hazard, horizon_days: int, as_of: date
    ) -> ForecastBatch:
        self.calls += 1
        if self.failing:
            raise RiskModelError("down")
        return await self.inner.forecast(ubigeos, hazard, horizon_days, as_of)


def make(
    model: CountingModel | None = None, ttl: int = 300, clock: FixedClock | None = None
) -> tuple[RiskService, CountingModel, FixedClock]:
    model = model or CountingModel()
    clock = clock or FixedClock(datetime(2026, 12, 3, 10, tzinfo=UTC))
    return RiskService(model, clock, cache_seconds=ttl), model, clock


async def test_forecast_returns_one_forecast_per_requested_ubigeo_in_order() -> None:
    service, _, _ = make()
    batch = await service.forecast(["130105", "130101"], Hazard.RAINFALL, 30)
    assert [f.ubigeo for f in batch.forecasts] == ["130105", "130101"]
    assert batch.hazard is Hazard.RAINFALL
    assert batch.horizon_days == 30
    assert batch.source == "simulated"


async def test_forecast_uses_the_clock_date_as_the_reference_day() -> None:
    service, _, _ = make()
    batch = await service.forecast(["130101"], Hazard.RAINFALL, 7)
    first = batch.forecasts[0].series[0].date
    assert first == AS_OF + timedelta(days=1)


@pytest.mark.parametrize("horizon", [0, 1, 10, 31, 60])
async def test_horizon_must_be_7_15_or_30(horizon: int) -> None:
    service, model, _ = make()
    with pytest.raises(ValidationError, match="horizon"):
        await service.forecast(["130101"], Hazard.RAINFALL, horizon)
    assert model.calls == 0


@pytest.mark.parametrize("bad", ["13010", "1301011", "13010a", "", " 130101"])
async def test_ubigeo_must_be_six_digits(bad: str) -> None:
    service, model, _ = make()
    with pytest.raises(ValidationError, match="ubigeo"):
        await service.forecast([bad], Hazard.RAINFALL, 30)
    assert model.calls == 0


async def test_between_one_and_fifty_ubigeos_are_accepted() -> None:
    service, _, _ = make()
    with pytest.raises(ValidationError, match="at least one"):
        await service.forecast([], Hazard.RAINFALL, 30)
    too_many = [f"{n:06d}" for n in range(51)]
    with pytest.raises(ValidationError, match="at most 50"):
        await service.forecast(too_many, Hazard.RAINFALL, 30)
    fifty = [f"{n:06d}" for n in range(50)]
    assert len((await service.forecast(fifty, Hazard.RAINFALL, 30)).forecasts) == 50


async def test_duplicate_ubigeos_are_asked_once() -> None:
    service, _, _ = make()
    batch = await service.forecast(["130101", "130101"], Hazard.RAINFALL, 30)
    assert [f.ubigeo for f in batch.forecasts] == ["130101"]


async def test_unknown_hazard_is_a_validation_error() -> None:
    service, _, _ = make()
    with pytest.raises(ValidationError, match="hazard"):
        await service.forecast(["130101"], "tsunami", 30)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("name", "hazard"),
    [("rainfall", Hazard.RAINFALL), ("flood", Hazard.FLOOD), ("wind", Hazard.WIND)],
)
def test_hazard_values_are_the_api_names(name: str, hazard: Hazard) -> None:
    assert Hazard(name) is hazard


async def test_hazard_the_model_does_not_cover_raises_without_calling_it() -> None:
    model = CountingModel(hazards=frozenset({Hazard.RAINFALL}))
    service, _, _ = make(model)
    with pytest.raises(HazardNotSupportedError) as info:
        await service.forecast(["130101"], Hazard.WIND, 30)
    assert info.value.code == "hazard_not_supported"
    assert model.calls == 0
    assert service.supported_hazards() == frozenset({Hazard.RAINFALL})


async def test_repeated_request_is_served_from_cache() -> None:
    service, model, _ = make()
    first = await service.forecast(["130101", "130105"], Hazard.RAINFALL, 30)
    second = await service.forecast(["130105", "130101"], Hazard.RAINFALL, 30)
    assert model.calls == 1
    assert second.forecasts[0].ubigeo == "130105"  # follows the caller's order
    assert {f.ubigeo: f.probability for f in first.forecasts} == {
        f.ubigeo: f.probability for f in second.forecasts
    }


async def test_different_hazard_or_horizon_is_not_shared() -> None:
    service, model, _ = make()
    await service.forecast(["130101"], Hazard.RAINFALL, 30)
    await service.forecast(["130101"], Hazard.RAINFALL, 15)
    await service.forecast(["130101"], Hazard.FLOOD, 30)
    assert model.calls == 3


async def test_cache_expires_after_the_ttl() -> None:
    clock = FixedClock(datetime(2026, 12, 3, 10, tzinfo=UTC))
    service, model, _ = make(ttl=60, clock=clock)
    await service.forecast(["130101"], Hazard.RAINFALL, 30)
    clock._now = clock._now + timedelta(seconds=59)
    await service.forecast(["130101"], Hazard.RAINFALL, 30)
    assert model.calls == 1
    clock._now = clock._now + timedelta(seconds=2)
    await service.forecast(["130101"], Hazard.RAINFALL, 30)
    assert model.calls == 2


async def test_cache_disabled_with_zero_seconds() -> None:
    service, model, _ = make(ttl=0)
    await service.forecast(["130101"], Hazard.RAINFALL, 30)
    await service.forecast(["130101"], Hazard.RAINFALL, 30)
    assert model.calls == 2


async def test_failures_are_not_cached() -> None:
    service, model, _ = make()
    model.failing = True
    with pytest.raises(RiskModelError):
        await service.forecast(["130101"], Hazard.RAINFALL, 30)
    model.failing = False
    assert (await service.forecast(["130101"], Hazard.RAINFALL, 30)).forecasts
    assert model.calls == 2


async def test_reference_day_is_the_date_in_lima_not_utc() -> None:
    # 02:00 UTC on Dec 4 is still 21:00 on Dec 3 in Lima (UTC-5).
    late_evening = FixedClock(datetime(2026, 12, 4, 2, tzinfo=UTC))
    service, _, _ = make(clock=late_evening)
    batch = await service.forecast(["130101"], Hazard.RAINFALL, 7)
    # The series starts the day after the reference day.
    assert batch.forecasts[0].series[0].date == date(2026, 12, 4)
