import logging
from uuid import UUID, uuid4

import httpx
import pytest

from api.main import create_app
from core.container import Container
from core.modules.auth import AuthService, TokenClaims
from core.testing import InMemoryObjectStorage
from tests.conftest import Env, bearer, make_env


async def test_health_is_public_and_enveloped(env: Env) -> None:
    response = await env.client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ok"}}
    assert response.headers["x-request-id"]


async def test_openapi_is_public(env: Env) -> None:
    assert (await env.client.get("/openapi.json")).status_code == 200


async def test_missing_token_is_401_with_error_body(env: Env) -> None:
    response = await env.client.get("/api/v1/evidence")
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
        "/api/v1/evidence",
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


# --- verifier probes (HTTP layer) ---
async def make_client() -> tuple[Container, InMemoryObjectStorage, httpx.AsyncClient]:
    container, storage = await make_env()
    transport = httpx.ASGITransport(app=create_app(container), raise_app_exceptions=False)
    return container, storage, httpx.AsyncClient(transport=transport, base_url="http://t")


async def test_probe_public_paths_do_not_bypass_auth_by_prefix() -> None:
    _, _, client = await make_client()
    assert (await client.get("/health")).status_code == 200
    for path in ["/health/", "/healthx", "//health", "/docs/", "/openapi.json/x", "/HEALTH"]:
        assert (await client.get(path)).status_code in (401, 404, 307), path
    assert (await client.get("/api/v1/me")).status_code == 401
    assert (
        await client.get("/api/v1/me", headers={"Authorization": "Basic abc"})
    ).status_code == 401
    assert (await client.get("/api/v1/me", headers={"Authorization": "Bearer "})).status_code == 401


async def test_probe_options_returns_no_data() -> None:
    _, _, client = await make_client()
    for path in ["/api/v1/evidence", "/api/v1/me", "/api/v1/evidence/uploads"]:
        assert "data" not in (await client.options(path)).text


async def test_probe_viewer_cannot_write_anywhere() -> None:
    _, _, client = await make_client()
    body = {"filename": "a.jpg"}
    denied = await client.post("/api/v1/evidence/uploads", json=body, headers=bearer("viewer"))
    assert denied.status_code == 403
    created = await client.post("/api/v1/evidence/uploads", json=body, headers=bearer("analyst"))
    assert created.status_code == 201
    writes = [
        (
            "/api/v1/evidence/photos",
            {"storage_path": created.json()["data"]["path"], "client_code": "C"},
        ),
        (
            "/api/v1/evidence/documents",
            {"storage_path": created.json()["data"]["path"], "client_code": "C"},
        ),
    ]
    for path, payload in writes:
        assert (await client.post(path, json=payload, headers=bearer("viewer"))).status_code == 403
    assert (await client.get("/api/v1/evidence", headers=bearer("viewer"))).status_code == 200


async def test_probe_role_comes_from_db_not_from_claims() -> None:
    container, _, client = await make_client()

    class Verifier:
        async def verify(self, token: str) -> TokenClaims:
            return TokenClaims(UUID(int=5), None)

    container.auth_service = AuthService(Verifier(), container.user_service)
    response = await client.get("/api/v1/me", headers=bearer("anything"))
    assert response.json()["data"]["role"] == "viewer"


async def test_probe_storage_path_is_scoped_to_the_evidence_upload_form() -> None:
    _, storage, client = await make_client()
    auth = bearer("analyst")
    await storage.upload(f"other/{uuid4()}.jpg", b"img")
    attacks = [
        f"other/{uuid4()}.jpg",
        f"evidence/uploads/../../other/{uuid4()}.jpg",
        f"evidence/uploads/..%2F..%2Fother/{uuid4()}.jpg",
        f"/evidence/uploads/{uuid4()}.jpg",
        f"evidence/uploads/{uuid4()}.exe",
        "evidence/uploads//../x.jpg",
        "evidence/uploads/a/../../x.jpg",
        "evidence/uploads/a\\..\\x.jpg",
        "evidence/uploads/.\x00.jpg",
    ]
    for path in attacks:
        response = await client.post(
            "/api/v1/evidence/photos",
            json={"storage_path": path, "client_code": "C"},
            headers=auth,
        )
        assert response.status_code in (404, 422), path


async def test_probe_upload_path_is_server_generated() -> None:
    _, _, client = await make_client()
    auth = bearer("analyst")
    evil = await client.post(
        "/api/v1/evidence/uploads", json={"filename": "../../evil.jpg"}, headers=auth
    )
    assert evil.status_code == 201
    assert evil.json()["data"]["path"].startswith("evidence/uploads/")
    assert ".." not in evil.json()["data"]["path"]
    wrong = await client.post("/api/v1/evidence/uploads", json={"filename": "a.txt"}, headers=auth)
    assert wrong.status_code == 422


async def test_probe_unhandled_errors_do_not_leak_details() -> None:
    container, _, client = await make_client()

    async def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("SECRET-DB-PASSWORD")

    container.evidence_repository.list = boom  # type: ignore[method-assign, assignment]
    response = await client.get("/api/v1/evidence", headers=bearer("viewer"))
    assert response.status_code == 500
    assert "SECRET" not in response.text and "Traceback" not in response.text
    assert response.json()["error"]["code"] == "internal_error"


async def test_probe_tokens_are_never_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    _, _, client = await make_client()
    await client.get("/api/v1/me", headers=bearer("viewer-SECRETTOKEN"))
    assert "SECRETTOKEN" not in caplog.text
