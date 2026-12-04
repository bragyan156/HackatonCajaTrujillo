from collections.abc import Iterator
from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth import Principal
from core.modules.user import Role
from core.testing import build_test_container
from worker.celery_app import celery_app
from worker.runtime import set_container_factory

ANALYST = Principal(UUID(int=7), "analyst@example.com", Role.ANALYST)


@pytest.fixture
def container() -> Iterator[Container]:
    """In-memory repos and storage."""
    instance = build_test_container()
    set_container_factory(lambda: instance)
    yield instance
    set_container_factory(None)


@pytest.fixture(autouse=True)
def eager() -> Iterator[None]:
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True
    yield
    celery_app.conf.task_always_eager = False
