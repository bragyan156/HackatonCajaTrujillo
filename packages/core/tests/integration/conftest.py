import os
import socket
from collections.abc import AsyncIterator
from urllib.parse import urlparse

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from core.config import Settings
from core.shared.infrastructure.db import SessionFactory, create_engine, create_session_factory


def _database_url() -> str:
    return os.environ.get("DATABASE_URL") or Settings().database_url


def _reachable(url: str) -> bool:
    parsed = urlparse(url.replace("+asyncpg", ""))
    try:
        with socket.create_connection((parsed.hostname or "127.0.0.1", parsed.port or 5432), 1):
            return True
    except OSError:
        return False


LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1", "host.docker.internal"})
ALLOW_REMOTE = "INTEGRATION_ALLOW_REMOTE_DB"


def _local(url: str) -> bool:
    """These tests DELETE every row of the platform tables when they finish, so they only run
    against a local database unless ``INTEGRATION_ALLOW_REMOTE_DB=1`` says otherwise."""
    host = urlparse(url.replace("+asyncpg", "")).hostname or "127.0.0.1"
    return host in LOCAL_HOSTS or host.endswith(".localhost")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    url = _database_url()
    if not _local(url) and os.environ.get(ALLOW_REMOTE) != "1":
        reason = f"DATABASE_URL is not local; set {ALLOW_REMOTE}=1 to run (it deletes data)"
    elif _reachable(url):
        return
    else:
        reason = "database at DATABASE_URL is unreachable"
    skip = pytest.mark.skip(reason=reason)
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    engine = create_engine(_database_url())
    yield engine
    await engine.dispose()


@pytest.fixture
async def session_factory(engine: AsyncEngine) -> AsyncIterator[SessionFactory]:
    factory = create_session_factory(engine)
    yield factory
    async with factory() as session, session.begin():
        for table in (
            "predictions_batches",
            "model_versions",
            "models",
            "training_jobs",
            "cleaning_runs",
            "cleaning_pipelines",
            "extraction_runs",
            "sources",
        ):
            await session.execute(text(f"delete from {table}"))
        await session.execute(text("delete from datasets"))
        await session.execute(text("delete from jobs"))
