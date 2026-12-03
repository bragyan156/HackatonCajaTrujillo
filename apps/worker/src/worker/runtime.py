"""Bridges synchronous Celery tasks to the async core services.

Each task builds a fresh container (so its engine and HTTP client live on the task's own
event loop), runs one core service call, and closes the container.
"""

import asyncio
from collections.abc import Awaitable, Callable

from core.config import Settings
from core.container import Container, build_container

ContainerFactory = Callable[[], Container]


def _default_factory() -> Container:
    return build_container(Settings())


_factory: ContainerFactory = _default_factory


def set_container_factory(factory: ContainerFactory | None) -> None:
    """Override how tasks get a container (tests inject an in-memory one)."""
    global _factory
    _factory = factory or _default_factory


def run_with_container(work: Callable[[Container], Awaitable[None]]) -> None:
    async def main() -> None:
        container = _factory()
        try:
            await work(container)
        finally:
            await container.aclose()

    asyncio.run(main())
