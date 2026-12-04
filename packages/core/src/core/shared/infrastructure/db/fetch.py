"""Run read-only queries from synchronous code (the readers the sync services call).

Each call opens one connection on a throwaway engine (no pool to share across event loops),
runs the named queries in a read-only transaction and returns plain dict rows.
"""

import asyncio
from collections.abc import Callable, Coroutine, Mapping
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

Rows = list[dict[str, Any]]
Fetch = Callable[[Mapping[str, str], Mapping[str, object]], dict[str, Rows]]


def _blocking[T](factory: Callable[[], Coroutine[Any, Any, T]]) -> T:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(factory())
    # Called from inside an event loop: run on a thread that has none.
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(lambda: asyncio.run(factory())).result()


def make_fetch(database_url: str) -> Fetch:
    async def run(queries: Mapping[str, str], params: Mapping[str, object]) -> dict[str, Rows]:
        engine = create_async_engine(database_url, poolclass=NullPool)
        try:
            async with engine.connect() as conn:
                await conn.execute(text("set transaction read only"))
                out: dict[str, Rows] = {}
                for name, sql in queries.items():
                    result = await conn.execute(text(sql), dict(params))
                    out[name] = [dict(row) for row in result.mappings()]
                await conn.rollback()
                return out
        finally:
            await engine.dispose()

    def fetch(queries: Mapping[str, str], params: Mapping[str, object]) -> dict[str, Rows]:
        return _blocking(lambda: run(queries, params))

    return fetch
