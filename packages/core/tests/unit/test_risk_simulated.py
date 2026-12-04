from datetime import date, timedelta

import pytest

from core.modules.risk import Confidence, Hazard, SimulatedRiskModel

AS_OF = date(2026, 12, 3)
UBIGEOS = ["131201", "130401", "130101", "140101", "130105", "999999"]


async def test_same_request_gives_the_same_forecast() -> None:
    model = SimulatedRiskModel()
    a = await model.forecast(UBIGEOS, Hazard.RAINFALL, 30, AS_OF)
    b = await model.forecast(UBIGEOS, Hazard.RAINFALL, 30, AS_OF)
    assert a == b


async def test_batch_metadata_marks_the_forecasts_as_simulated() -> None:
    batch = await SimulatedRiskModel().forecast(UBIGEOS, Hazard.FLOOD, 15, AS_OF)
    assert batch.source == "simulated"
    assert batch.model_version == "simulated"
    assert batch.hazard is Hazard.FLOOD
    assert batch.horizon_days == 15
    assert [f.ubigeo for f in batch.forecasts] == UBIGEOS


def test_supports_the_three_hazards() -> None:
    assert SimulatedRiskModel().supported_hazards() == frozenset(Hazard)


@pytest.mark.parametrize("hazard", list(Hazard))
@pytest.mark.parametrize("horizon", [7, 15, 30])
async def test_probabilities_are_within_bounds_and_series_covers_the_horizon(
    hazard: Hazard, horizon: int
) -> None:
    batch = await SimulatedRiskModel().forecast(UBIGEOS, hazard, horizon, AS_OF)
    for forecast in batch.forecasts:
        assert 0 <= forecast.probability <= 1
        assert len(forecast.series) == horizon
        assert [p.date for p in forecast.series] == [
            AS_OF + timedelta(days=i) for i in range(1, horizon + 1)
        ]
        assert all(0 <= p.probability <= 1 for p in forecast.series)
        assert forecast.window_start <= forecast.window_end
        assert forecast.window_start > AS_OF
        assert forecast.signals
        assert forecast.model_version == "simulated"


async def test_probability_grows_with_the_horizon_and_confidence_drops() -> None:
    model = SimulatedRiskModel()
    short = (await model.forecast(["131201"], Hazard.RAINFALL, 7, AS_OF)).forecasts[0]
    long = (await model.forecast(["131201"], Hazard.RAINFALL, 30, AS_OF)).forecasts[0]
    assert short.probability < long.probability
    assert short.confidence is Confidence.HIGH
    assert long.confidence is Confidence.LOW


async def test_known_districts_keep_the_demo_ranking() -> None:
    batch = await SimulatedRiskModel().forecast(
        ["131201", "130401", "130101", "140101", "130105"], Hazard.RAINFALL, 30, AS_OF
    )
    by_ubigeo = {f.ubigeo: f.probability for f in batch.forecasts}
    assert by_ubigeo["131201"] == 0.82
    assert by_ubigeo["131201"] > by_ubigeo["130401"] > by_ubigeo["140101"] > by_ubigeo["130101"]


async def test_unknown_district_gets_a_stable_probability_that_depends_on_the_hazard() -> None:
    model = SimulatedRiskModel()
    rain = (await model.forecast(["999999"], Hazard.RAINFALL, 30, AS_OF)).forecasts[0]
    again = (await model.forecast(["999999"], Hazard.RAINFALL, 30, AS_OF)).forecasts[0]
    wind = (await model.forecast(["999999"], Hazard.WIND, 30, AS_OF)).forecasts[0]
    assert rain.probability == again.probability
    assert rain.probability != wind.probability
