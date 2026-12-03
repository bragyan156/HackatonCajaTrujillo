from uuid import UUID

import pytest

from core.modules.auth.application.services.auth_service import AuthService
from core.modules.auth.domain.entities import Principal, TokenClaims
from core.modules.user.application.services.user_service import UserService
from core.modules.user.domain.value_objects import Role
from core.shared.domain.errors import ForbiddenError, UnauthorizedError
from core.testing import FakeTokenVerifier, InMemoryUserRoleRepository

USER = UUID(int=7)


@pytest.fixture
def roles() -> InMemoryUserRoleRepository:
    return InMemoryUserRoleRepository()


@pytest.fixture
def service(roles: InMemoryUserRoleRepository) -> AuthService:
    verifier = FakeTokenVerifier({"good": TokenClaims(USER, "u@example.com")})
    return AuthService(verifier, UserService(roles))


async def test_unknown_users_default_to_viewer(service: AuthService) -> None:
    principal = await service.authenticate("good")
    assert principal == Principal(USER, "u@example.com", Role.VIEWER)


async def test_role_comes_from_user_roles(
    service: AuthService, roles: InMemoryUserRoleRepository
) -> None:
    await roles.set_role(USER, Role.ADMIN)
    assert (await service.authenticate("good")).role is Role.ADMIN


async def test_bad_token_is_unauthorized(service: AuthService) -> None:
    with pytest.raises(UnauthorizedError):
        await service.authenticate("bad")


def test_require_role_raises_forbidden() -> None:
    viewer = Principal(USER, None, Role.VIEWER)
    viewer.require_role(Role.VIEWER)
    with pytest.raises(ForbiddenError):
        viewer.require_role(Role.ADMIN, Role.ANALYST)
