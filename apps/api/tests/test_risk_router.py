from datetime import date

from core.modules.risk import (
    ForecastBatch,
    Hazard,
    RiskModelError,
    RiskModelUnavailableError,
    RiskService,
    SimulatedRiskModel,
)
from tests.conftest import Env, bearer

URL = "/api/v1/risk/forecast"
VIEWER = bearer("viewer")


class StubModel:
    def __init__(self, error: Exception | None = None, hazards: set[Hazard] | None = None) -> None:
        self._error = error
        self._hazards = frozenset(hazards or {Hazard.RAINFALL})

    def supported_hazards(self) -> frozenset[Hazard]:
        return self._hazards

    async def forecast(
        self, ubigeos: list[str], hazard: Hazard, horizon_days: int, as_of: date
    ) -> ForecastBatch:
        if self._error:
            raise self._error
        return await SimulatedRiskModel().forecast(ubigeos, hazard, horizon_days, as_of)


def use_model(env: Env, model: StubModel) -> None:
    env.container.risk_service = RiskService(model, env.container.clock)


async def test_forecast_requires_authentication(env: Env) -> None:
    response = await env.client.get(URL, params={"ubigeo": "130101"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


async def test_any_authenticated_role_gets_the_forecast_envelope(env: Env) -> None:
    response = await env.client.get(
        URL,
        params={"hazard": "rainfall", "horizon_days": 15, "ubigeo": ["130101", "130105"]},
        headers=VIEWER,
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["hazard"] == "rainfall"
    assert data["horizon_days"] == 15
    assert data["source"] == "simulated"
    assert data["model_version"] == "simulated"
    # The test clock is 2026-01-01T00:00Z, which is still Dec 31 in Lima.
    assert data["generated_at"].startswith("2025-12-31")
    first = data["forecasts"][0]
    assert [f["ubigeo"] for f in data["forecasts"]] == ["130101", "130105"]
    assert set(first) == {
        "ubigeo",
        "probability",
        "window_start",
        "window_end",
        "confidence",
        "signals",
        "series",
    }
    assert 0 <= first["probability"] <= 1
    assert first["confidence"] == "medium"
    assert len(first["series"]) == 15
    assert set(first["series"][0]) == {"date", "probability"}
    assert first["window_start"] <= first["window_end"]


async def test_defaults_are_rainfall_at_30_days(env: Env) -> None:
    response = await env.client.get(URL, params={"ubigeo": "130101"}, headers=VIEWER)
    data = response.json()["data"]
    assert (data["hazard"], data["horizon_days"]) == ("rainfall", 30)


async def test_invalid_horizon_is_422(env: Env) -> None:
    response = await env.client.get(
        URL, params={"horizon_days": 10, "ubigeo": "130101"}, headers=VIEWER
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


async def test_invalid_or_missing_ubigeo_is_422(env: Env) -> None:
    for params in ({"ubigeo": "13010"}, {"ubigeo": "abcdef"}, {}):
        response = await env.client.get(URL, params=params, headers=VIEWER)
        assert response.status_code == 422, params
        assert response.json()["error"]["code"] == "validation_error"


async def test_more_than_fifty_ubigeos_is_422(env: Env) -> None:
    response = await env.client.get(
        URL, params={"ubigeo": [f"{n:06d}" for n in range(51)]}, headers=VIEWER
    )
    assert response.status_code == 422


async def test_unknown_hazard_is_422(env: Env) -> None:
    response = await env.client.get(
        URL, params={"hazard": "tsunami", "ubigeo": "130101"}, headers=VIEWER
    )
    assert response.status_code == 422


async def test_hazard_without_a_model_is_422_with_its_own_code(env: Env) -> None:
    use_model(env, StubModel())
    response = await env.client.get(
        URL, params={"hazard": "wind", "ubigeo": "130101"}, headers=VIEWER
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "hazard_not_supported"


async def test_model_failure_is_502(env: Env) -> None:
    use_model(env, StubModel(RiskModelError("The risk model API key was rejected")))
    response = await env.client.get(URL, params={"ubigeo": "130101"}, headers=VIEWER)
    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "code": "risk_model_failed",
            "message": "The risk model API key was rejected",
        }
    }


async def test_unreachable_model_is_503(env: Env) -> None:
    use_model(env, StubModel(RiskModelUnavailableError("Could not reach the risk model")))
    response = await env.client.get(URL, params={"ubigeo": "130101"}, headers=VIEWER)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "risk_model_unavailable"


async def test_hazards_lists_what_the_model_supports(env: Env) -> None:
    assert (await env.client.get("/api/v1/risk/hazards")).status_code == 401
    response = await env.client.get("/api/v1/risk/hazards", headers=VIEWER)
    assert response.status_code == 200
    assert response.json()["data"] == {"hazards": ["rainfall", "flood", "wind"]}
    use_model(env, StubModel())
    response = await env.client.get("/api/v1/risk/hazards", headers=VIEWER)
    assert response.json()["data"]["hazards"] == ["rainfall"]
