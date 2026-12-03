from uuid import UUID

import pytest

from core.container import Container
from core.modules.auth.domain.entities import Principal
from core.modules.user.domain.value_objects import Role
from core.testing import FixedClock, SequentialIds, build_test_container


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock()


@pytest.fixture
def ids() -> SequentialIds:
    return SequentialIds()


def _principal(n: int, role: Role) -> Principal:
    return Principal(user_id=UUID(int=n), email=f"{role.value}@example.com", role=role)


@pytest.fixture
def admin() -> Principal:
    return _principal(9001, Role.ADMIN)


@pytest.fixture
def analyst() -> Principal:
    return _principal(9002, Role.ANALYST)


@pytest.fixture
def viewer() -> Principal:
    return _principal(9003, Role.VIEWER)


@pytest.fixture
def container() -> Container:
    return build_test_container()
