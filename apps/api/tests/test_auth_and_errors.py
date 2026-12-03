import httpx

from api.main import create_app
from tests.conftest import Env, bearer, make_env


async def test_health_is_public_and_enveloped(env: Env) -> None:
    response = await env.client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ok"}}
    assert response.headers["x-request-id"]


async def test_openapi_is_public(env: Env) -> None:
    assert (await env.client.get("/openapi.json")).status_code == 200


async def test_missing_token_is_401_with_error_body(env: Env) -> None:
    response = await env.client.get("/api/v1/datasets")
    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "unauthorized"
    assert isinstance(body["error"]["message"], str)


async def test_invalid_token_is_401(env: Env) -> None:
    response = await env.client.get("/api/v1/me", headers=bearer("nope"))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


async def test_me_returns_principal_with_role(env: Env) -> None:
    response = await env.client.get("/api/v1/me", headers=bearer("analyst"))
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["email"] == "analyst@example.com" and data["role"] == "analyst"
    viewer = await env.client.get("/api/v1/me", headers=bearer("viewer"))
    assert viewer.json()["data"]["role"] == "viewer"


async def test_unknown_route_uses_error_body(env: Env) -> None:
    response = await env.client.get("/api/v1/nope", headers=bearer("admin"))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


async def test_cors_preflight_allows_configured_origin(env: Env) -> None:
    response = await env.client.options(
        "/api/v1/datasets",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


async def test_rate_limit_returns_429_error_body() -> None:
    container, _ = await make_env(rate_limit=2)
    transport = httpx.ASGITransport(app=create_app(container))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/health")).status_code == 200
        assert (await client.get("/health")).status_code == 200
        limited = await client.get("/health")
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "rate_limited"
