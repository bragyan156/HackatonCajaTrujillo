from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest

from api.main import create_app
from core.config import Settings
from core.modules.auth import TokenClaims
from core.testing import (
    InMemoryForecastReader,
    InMemoryModelReports,
    build_test_container,
    sample_forecast_run,
)
from tests.conftest import VIEWER_ID, bearer

VIEWER = bearer("viewer")
BASE = "/api/v1/credit-risk"
RUN = sample_forecast_run()
REPORTS = {"atraso": {"model_name": "lightgbm"}, "clima": [{"horizon": 1}]}


async def _client(**overrides: Any) -> AsyncIterator[httpx.AsyncClient]:
    container = build_test_container(
        tokens={"viewer": TokenClaims(VIEWER_ID, "viewer@example.com")},
        settings=Settings(job_queue_backend="inline", api_rate_limit_per_minute=0),
        **overrides,
    )
    transport = httpx.ASGITransport(app=create_app(container))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    async for c in _client(
        forecast_reader=InMemoryForecastReader(RUN), model_reports=InMemoryModelReports(REPORTS)
    ):
        yield c


@pytest.fixture
async def empty() -> AsyncIterator[httpx.AsyncClient]:
    async for c in _client():
        yield c


async def _data(client: httpx.AsyncClient, path: str, **params: Any) -> Any:
    response = await client.get(f"{BASE}{path}", params=params, headers=VIEWER)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_requires_a_token_and_says_when_nothing_was_computed(
    client: httpx.AsyncClient, empty: httpx.AsyncClient
) -> None:
    assert (await client.get(f"{BASE}/forecast/summary")).status_code == 401
    missing = await empty.get(f"{BASE}/forecast/summary", headers=VIEWER)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "forecast_not_found"
    no_reports = await empty.get(f"{BASE}/models", headers=VIEWER)
    assert no_reports.status_code == 404
    assert no_reports.json()["error"]["code"] == "model_report_not_found"


async def test_options_list_what_the_filters_can_take(client: httpx.AsyncClient) -> None:
    data = await _data(client, "/forecast/options")
    assert data["data_until"] == "2025-12" and data["max_months"] == 6
    assert data["estados"] == ["critico", "alto", "medio", "bajo", "sin_dato"]
    assert data["departamentos"] == ["LA LIBERTAD", "LAMBAYEQUE", "LIMA"]
    assert data["asesores"] == [
        {"asesor_id": "AS001", "agencia_id": "AG01"},
        {"asesor_id": "AS002", "agencia_id": "AG02"},
    ]


async def test_summary_matches_the_stored_totals_and_refilters(client: httpx.AsyncClient) -> None:
    stored = RUN.totals_for(3)
    data = await _data(client, "/forecast/summary", meses=3)
    totals = data["totals"]
    assert totals["meses"] == 3
    assert (totals["periodo_desde"], totals["periodo_hasta"]) == ("2026-01", "2026-03")
    assert totals["clientes"] == stored.clientes == 4
    assert totals["zonas_por_estado"] == stored.zonas_por_estado
    assert totals["gasto_provisiones_esperado"] == pytest.approx(stored.gasto_provisiones_esperado)
    assert totals["gasto_provisiones_esperado"] == pytest.approx(
        totals["provision_requerida_esperada"] - totals["provision_constituida"]
    )

    one = (await _data(client, "/forecast/summary", meses=3, asesor_id="AS001"))["totals"]
    expected = [c for c in RUN.credits if c.meses == 3 and c.asesor_id == "AS001"]
    assert (one["clientes"], one["creditos"]) == (2, 2)
    assert one["gasto_provisiones_esperado"] == pytest.approx(
        sum(c.gasto_provisiones_esperado for c in expected)
    )


async def test_zones_cover_every_district_and_filter_by_state_and_adviser(
    client: httpx.AsyncClient,
) -> None:
    zones = await _data(client, "/forecast/zones", meses=3)
    assert {z["ubigeo"] for z in zones} == {"130101", "140101", "150101"}
    gastos = [z["gasto_provisiones_esperado"] for z in zones]
    assert gastos == sorted(gastos, reverse=True)
    trujillo = next(z for z in zones if z["ubigeo"] == "130101")
    assert trujillo["estado"] == "critico" and trujillo["clientes"] == 3

    critical = await _data(client, "/forecast/zones", meses=3, estado="critico")
    assert [z["ubigeo"] for z in critical] == ["130101"]
    several = await client.get(
        f"{BASE}/forecast/zones",
        params=[("meses", "3"), ("estado", "critico"), ("estado", "bajo")],
        headers=VIEWER,
    )
    assert {z["ubigeo"] for z in several.json()["data"]} == {"130101", "140101"}

    with_clients = await _data(client, "/forecast/zones", meses=3, solo_con_clientes="true")
    assert {z["ubigeo"] for z in with_clients} == {"130101", "140101"}

    adviser = await _data(client, "/forecast/zones", meses=3, asesor_id="AS002")
    by_ubigeo = {z["ubigeo"]: z for z in adviser}
    assert set(by_ubigeo) == {"130101", "140101"}
    assert by_ubigeo["130101"]["clientes"] == 1  # only the AS002 client of Trujillo
    assert by_ubigeo["130101"]["estado"] == "critico"  # the climate does not change


async def test_zone_detail_has_the_month_by_month_climate(client: httpx.AsyncClient) -> None:
    detail = await _data(client, "/forecast/zones/130101", meses=6)
    assert detail["zone"]["meses"] == 6
    assert [m["horizonte"] for m in detail["months"]] == [1, 2, 3, 4, 5, 6]
    assert detail["months"][0]["periodo"] == "2026-01"
    assert all(m["estado"] == "critico" for m in detail["months"])
    missing = await client.get(f"{BASE}/forecast/zones/999999", headers=VIEWER)
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "zone_not_found"
    bad = await client.get(f"{BASE}/forecast/zones/12", headers=VIEWER)
    assert bad.status_code == 422


async def test_credits_are_paged_ordered_and_filtered(client: httpx.AsyncClient) -> None:
    page = await _data(client, "/forecast/credits", meses=3, limit=2)
    assert (page["total"], page["limit"], page["offset"], page["clientes"]) == (4, 2, 0, 4)
    assert len(page["items"]) == 2
    first = page["items"][0]
    assert first["gasto_provisiones_esperado"] >= page["items"][1]["gasto_provisiones_esperado"]
    assert set(first["prob_tramos"]) == {"0", "1-8", "9-30", "31-60", "61-120", "121-365", ">365"}
    assert sum(first["prob_tramos"].values()) == pytest.approx(1.0)
    assert first["gasto_provisiones_esperado"] == pytest.approx(
        first["provision_requerida_esperada"] - first["provision_constituida"]
    )
    rest = await _data(client, "/forecast/credits", meses=3, limit=2, offset=2)
    seen = {c["credito_id"] for c in page["items"] + rest["items"]}
    assert len(seen) == 4

    affected = await _data(client, "/forecast/credits", meses=3, solo_afectados="true")
    assert [c["credito_id"] for c in affected["items"]] == ["CR0000001"]
    assert all(c["afectado"] for c in affected["items"])

    by_risk = await _data(client, "/forecast/credits", meses=3, orden="prob_deterioro")
    probs = [c["prob_deterioro"] for c in by_risk["items"]]
    assert probs == sorted(probs, reverse=True)


async def test_invalid_queries_are_422(client: httpx.AsyncClient) -> None:
    for params in ({"meses": 7}, {"meses": 0}, {"estado": "rojo"}, {"orden": "x"}, {"limit": 0}):
        response = await client.get(f"{BASE}/forecast/credits", params=params, headers=VIEWER)
        assert response.status_code == 422, params
        assert response.json()["error"]["code"] == "validation_error"


async def test_model_reports_are_passed_through(client: httpx.AsyncClient) -> None:
    assert await _data(client, "/models") == REPORTS
