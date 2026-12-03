from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import UUID

import httpx
import pytest

from api.main import create_app
from core.config import Settings
from core.container import Container
from core.modules.auth import TokenClaims
from core.modules.user import Role
from core.testing import InMemoryObjectStorage, build_test_container

ADMIN_ID, ANALYST_ID, VIEWER_ID = UUID(int=1001), UUID(int=1002), UUID(int=1003)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@dataclass
class Env:
    container: Container
    client: httpx.AsyncClient
    storage: InMemoryObjectStorage


async def make_env(rate_limit: int = 0) -> tuple[Container, InMemoryObjectStorage]:
    container = build_test_container(
        tokens={
            "admin": TokenClaims(ADMIN_ID, "admin@example.com"),
            "analyst": TokenClaims(ANALYST_ID, "analyst@example.com"),
            "viewer": TokenClaims(VIEWER_ID, "viewer@example.com"),
        },
        settings=Settings(
            job_queue_backend="inline",
            api_rate_limit_per_minute=rate_limit,
            api_cors_origins="http://localhost:5173",
        ),
    )
    await container.user_role_repository.set_role(ADMIN_ID, Role.ADMIN)
    await container.user_role_repository.set_role(ANALYST_ID, Role.ANALYST)
    assert isinstance(container.storage, InMemoryObjectStorage)
    return container, container.storage


@pytest.fixture
async def env() -> AsyncIterator[Env]:
    container, storage = await make_env()
    transport = httpx.ASGITransport(app=create_app(container))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield Env(container, client, storage)
