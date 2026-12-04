from typing import Any
from uuid import UUID

import pytest

from tests.conftest import Env, bearer
from tests.test_evidence_router import ANALYST, REVIEWED, VIEWER

ADMIN = bearer("admin")
UNKNOWN = UUID(int=7)
BASE = "/api/v1/evidence"

MUTATING = [
    ("post", f"{BASE}/uploads", {"filename": "a.jpg"}),
    ("post", f"{BASE}/photos", {"storage_path": "x", "client_code": "C"}),
    ("post", f"{BASE}/documents", {"storage_path": "x", "client_code": "C"}),
    ("put", f"{BASE}/{UNKNOWN}/extraction", REVIEWED),
    ("post", f"{BASE}/{UNKNOWN}/confirm", None),
]
READS = [BASE, f"{BASE}/summary", f"{BASE}/{UNKNOWN}", f"{BASE}/{UNKNOWN}/image-url"]


@pytest.mark.parametrize(("method", "url", "body"), MUTATING)
async def test_only_writers_reach_mutating_endpoints(
    env: Env, method: str, url: str, body: Any
) -> None:
    send = getattr(env.client, method)
    kwargs = {"json": body} if body is not None else {}
    assert (await send(url, **kwargs)).status_code == 401
    assert (await send(url, headers=bearer("bogus"), **kwargs)).status_code == 401
    assert (await send(url, headers=VIEWER, **kwargs)).status_code == 403
    for writer in (ANALYST, ADMIN):
        # Past the role guard: the request fails only on its own data.
        assert (await send(url, headers=writer, **kwargs)).status_code in (201, 404, 422)


@pytest.mark.parametrize("url", READS)
async def test_every_authenticated_user_reads(env: Env, url: str) -> None:
    assert (await env.client.get(url)).status_code == 401
    assert (await env.client.get(url, headers=VIEWER)).status_code in (200, 404)
