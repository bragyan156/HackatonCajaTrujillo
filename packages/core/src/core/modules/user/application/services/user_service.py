from uuid import UUID

from core.modules.user.application.ports import UserRoleRepositoryPort
from core.modules.user.domain.value_objects import DEFAULT_ROLE, Role


class UserService:
    def __init__(self, roles: UserRoleRepositoryPort) -> None:
        self._roles = roles

    async def get_role(self, user_id: UUID) -> Role:
        """Role of a user; anyone without a ``user_roles`` row is a viewer."""
        return await self._roles.get_role(user_id) or DEFAULT_ROLE
