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


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    if _reachable(_database_url()):
        return
    skip = pytest.mark.skip(reason="database at DATABASE_URL is unreachable")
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
            "evidence",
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
