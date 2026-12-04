import json
from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Any

import httpx
import pytest

from core.modules.risk import (
    Confidence,
    Hazard,
    HazardNotSupportedError,
    HttpRiskModel,
    RiskModelError,
    RiskModelUnavailableError,
)

BASE = "https://model.test"
AS_OF = date(2026, 12, 3)

GOOD: dict[str, Any] = {
    "model_version": "rain-2026.12",
    "generated_at": "2026-12-03T06:00:00Z",
    "forecasts": [
        {
            "ubigeo": "130101",
            "probability": 0.42,
            "window_start": "2026-12-10",
            "window_end": "2026-12-14",
            "confidence": "medium",
            "signals": ["Soil saturated"],
            "series": [{"date": "2026-12-04", "probability": 0.1}],
        },
        {
            "ubigeo": "130105",
            "probability": 0.1,
            "window_start": "2026-12-10",
            "window_end": "2026-12-12",
            "confidence": "high",
        },
    ],
}


def model(
    handler: Callable[[httpx.Request], httpx.Response], api_key: str | None = "secret"
) -> HttpRiskModel:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return HttpRiskModel(base_url=BASE, api_key=api_key, timeout=5, client=client)


async def call(m: HttpRiskModel) -> Any:
    return await m.forecast(["130101", "130105"], Hazard.RAINFALL, 30, AS_OF)


async def test_sends_the_documented_request_with_bearer_token() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=GOOD)

    await call(model(handler))
    request = seen[0]
    assert request.method == "POST"
    assert str(request.url) == f"{BASE}/v1/forecast"
    assert request.headers["authorization"] == "Bearer secret"
    assert json.loads(request.content) == {
        "ubigeos": ["130101", "130105"],
        "hazard": "rainfall",
        "horizon_days": 30,
        "as_of": "2026-12-03",
    }


async def test_trailing_slash_in_the_base_url_is_ignored_and_no_key_sends_no_header() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=GOOD)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    adapter = HttpRiskModel(base_url=BASE + "/", api_key=None, timeout=5, client=client)
    await call(adapter)
    assert str(seen[0].url) == f"{BASE}/v1/forecast"
    assert "authorization" not in seen[0].headers


async def test_maps_the_response_to_a_model_batch() -> None:
    batch = await call(model(lambda _: httpx.Response(200, json=GOOD)))
    assert batch.source == "model"
    assert batch.model_version == "rain-2026.12"
    assert batch.generated_at == datetime(2026, 12, 3, 6, tzinfo=UTC)
    assert batch.hazard is Hazard.RAINFALL
    assert batch.horizon_days == 30
    first, second = batch.forecasts
    assert (first.ubigeo, first.probability, first.confidence) == (
        "130101",
        0.42,
        Confidence.MEDIUM,
    )
    assert first.window_start == date(2026, 12, 10)
    assert first.window_end == date(2026, 12, 14)
    assert first.signals == ["Soil saturated"]
    assert [(p.date, p.probability) for p in first.series] == [(date(2026, 12, 4), 0.1)]
    assert first.model_version == "rain-2026.12"
    assert second.signals == []
    assert second.series == []


def test_by_default_only_rainfall_is_supported() -> None:
    adapter = HttpRiskModel(base_url=BASE, api_key=None, timeout=5)
    assert adapter.supported_hazards() == frozenset({Hazard.RAINFALL})


@pytest.mark.parametrize(
    ("status", "error", "text"),
    [
        (401, RiskModelError, "rejected"),
        (403, RiskModelError, "rejected"),
        (404, HazardNotSupportedError, "does not cover"),
        (422, HazardNotSupportedError, "does not cover"),
        (429, RiskModelUnavailableError, "rate limited"),
        (500, RiskModelError, r"failed \(500\)"),
        (503, RiskModelError, r"failed \(503\)"),
    ],
)
async def test_http_errors_become_domain_errors(
    status: int, error: type[Exception], text: str
) -> None:
    with pytest.raises(error, match=text) as info:
        await call(model(lambda _: httpx.Response(status, json={"detail": "x"})))
    assert type(info.value) is error


async def test_network_failure_is_unavailable() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    with pytest.raises(RiskModelUnavailableError, match="Could not reach"):
        await call(model(handler))


async def test_timeout_is_unavailable() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    with pytest.raises(RiskModelUnavailableError, match="timed out"):
        await call(model(handler))


@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        b"[]",
        json.dumps({"model_version": "v", "generated_at": "2026-12-03T00:00:00Z"}).encode(),
        json.dumps(
            {
                **GOOD,
                "forecasts": [{**GOOD["forecasts"][0], "probability": 1.5}, GOOD["forecasts"][1]],
            }
        ).encode(),
        json.dumps(
            {
                **GOOD,
                "forecasts": [
                    {**GOOD["forecasts"][0], "confidence": "certain"},
                    GOOD["forecasts"][1],
                ],
            }
        ).encode(),
        json.dumps({**GOOD, "generated_at": "yesterday"}).encode(),
    ],
)
async def test_malformed_bodies_are_rejected(body: bytes) -> None:
    with pytest.raises(RiskModelError, match="unexpected") as info:
        await call(model(lambda _: httpx.Response(200, content=body)))
    assert type(info.value) is RiskModelError


async def test_a_missing_requested_ubigeo_is_an_error() -> None:
    partial = {**GOOD, "forecasts": [GOOD["forecasts"][0]]}
    with pytest.raises(RiskModelError, match="130105"):
        await call(model(lambda _: httpx.Response(200, json=partial)))


async def test_unrequested_ubigeos_are_ignored_and_order_follows_the_request() -> None:
    extra = {
        **GOOD,
        "forecasts": [
            {**GOOD["forecasts"][1], "ubigeo": "999999"},
            GOOD["forecasts"][1],
            GOOD["forecasts"][0],
        ],
    }
    batch = await call(model(lambda _: httpx.Response(200, json=extra)))
    assert [f.ubigeo for f in batch.forecasts] == ["130101", "130105"]
