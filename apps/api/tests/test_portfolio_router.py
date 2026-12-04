from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest

from api.main import create_app
from core.config import Settings
from core.modules.auth import TokenClaims
from core.modules.user import Role
from core.testing import InMemoryPortfolioReader, build_test_container, sample_portfolio_data
from tests.conftest import ADMIN_ID, ANALYST_ID, VIEWER_ID, bearer

BASE = "/api/v1/portfolio"
ADMIN, ANALYST, VIEWER = bearer("admin"), bearer("analyst"), bearer("viewer")


async def _client(data: bool = True) -> AsyncIterator[httpx.AsyncClient]:
    container = build_test_container(
        tokens={
            "admin": TokenClaims(ADMIN_ID, "gerente@example.com"),
            "analyst": TokenClaims(ANALYST_ID, "asesor@example.com"),
            "viewer": TokenClaims(VIEWER_ID, "viewer@example.com"),
        },
        settings=Settings(job_queue_backend="inline", api_rate_limit_per_minute=0),
        portfolio_reader=InMemoryPortfolioReader(sample_portfolio_data() if data else None),
    )
    await container.user_role_repository.set_role(ADMIN_ID, Role.ADMIN)
    await container.user_role_repository.set_role(ANALYST_ID, Role.ANALYST)
    transport = httpx.ASGITransport(app=create_app(container))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    async for c in _client():
        yield c


async def _data(
    client: httpx.AsyncClient, path: str, headers: dict[str, str], **params: Any
) -> Any:
    response = await client.get(f"{BASE}{path}", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_requires_a_token_and_says_when_there_is_no_portfolio(
    client: httpx.AsyncClient,
) -> None:
    assert (await client.get(f"{BASE}/workspace")).status_code == 401
    async for empty in _client(data=False):
        missing = await empty.get(f"{BASE}/workspace", headers=ADMIN)
        assert missing.status_code == 404
        assert missing.json()["error"]["code"] == "portfolio_not_found"


async def test_admin_gets_the_zone_workspace(client: httpx.AsyncClient) -> None:
    ws = await _data(client, "/workspace", ADMIN)
    assert ws["profile"] == {
        "perfil": "jefe",
        "nombre": "Lucía Vásquez",
        "cargo": "Jefatura de zona",
        "ambito": "Zona Norte · 2 agencias",
        "asesor_id": None,
        "agencia_id": None,
    }
    assert ws["data_until"] == "2025-12"
    trujillo = ws["agencies"][0]
    assert (trujillo["agencia_id"], trujillo["nombre"], trujillo["clientes"]) == (
        "AG-1301",
        "Trujillo",
        3,
    )
    assert trujillo["clientes_por_nivel"] == {
        "critico": 1,
        "vulnerable": 1,
        "expuesto": 0,
        "bajo": 1,
    }
    assert len(await _data(client, "/clients", ADMIN)) == 4


async def test_analysts_and_viewers_get_the_demo_advisor(client: httpx.AsyncClient) -> None:
    for headers in (ANALYST, VIEWER):
        ws = await _data(client, "/workspace", headers)
        assert (ws["profile"]["perfil"], ws["profile"]["nombre"]) == ("asesor", "Carlos Pretell")
        clients = await _data(client, "/clients", headers)
        assert [c["cliente_id"] for c in clients] == ["CL000002", "CL000001"]
        assert (clients[0]["nivel_riesgo"], clients[0]["prob_deterioro"]) == ("critico", 0.8)


async def test_trend_and_monitor(client: httpx.AsyncClient) -> None:
    trend = await _data(client, "/trend", ADMIN, agencia_id="AG-1312")
    assert [(p["periodo"], p["saldo_capital"]) for p in trend] == [
        ("2025-11", 1000.0),
        ("2025-12", 2000.0),
    ]
    m = await _data(client, "/monitor", ADMIN, meses=2)
    assert (m["meses"], m["periodo_hasta"]) == (2, "2026-02")
    assert [a["distrito"] for a in m["alerts"]] == ["Viru", "Trujillo"]
    viru = next(a for a in m["agencies"] if a["agencia_id"] == "AG-1312")
    assert viru["serie"] == [
        {"periodo": "2026-01", "probabilidad": 0.25},
        {"periodo": "2026-02", "probabilidad": 0.5},
    ]


async def test_rejects_invalid_windows_and_agencies(client: httpx.AsyncClient) -> None:
    assert (
        await client.get(f"{BASE}/monitor", params={"meses": 7}, headers=ADMIN)
    ).status_code == 422
    too_far = await client.get(f"{BASE}/monitor", params={"meses": 4}, headers=ADMIN)
    assert too_far.status_code == 422
    assert too_far.json()["error"]["code"] == "invalid_monitor_window"
    assert (
        await client.get(f"{BASE}/trend", params={"agencia_id": "x"}, headers=ADMIN)
    ).status_code == 422


async def test_an_analyst_linked_to_an_advisor_gets_their_own_portfolio() -> None:
    from dataclasses import replace

    data = sample_portfolio_data()
    advisors = tuple(
        replace(a, user_id=str(ANALYST_ID)) if a.asesor_id == "AS-1301-02" else a
        for a in data.advisors
    )
    container = build_test_container(
        tokens={"analyst": TokenClaims(ANALYST_ID, "asesor01@cajatrujillo.com")},
        settings=Settings(job_queue_backend="inline", api_rate_limit_per_minute=0),
        portfolio_reader=InMemoryPortfolioReader(replace(data, advisors=advisors)),
    )
    await container.user_role_repository.set_role(ANALYST_ID, Role.ANALYST)
    transport = httpx.ASGITransport(app=create_app(container))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        ws = await _data(client, "/workspace", ANALYST)
        assert (ws["profile"]["nombre"], ws["profile"]["asesor_id"]) == (
            "Luz Castillo",
            "AS-1301-02",
        )
        clients = await _data(client, "/clients", ANALYST)
        assert clients and {c["asesor_id"] for c in clients} == {"AS-1301-02"}
        await _data(client, "/trend", ANALYST)  # 200 (no trend rows for her in the sample)
        assert (await _data(client, "/monitor", ANALYST, meses=3))["meses"] == 3
