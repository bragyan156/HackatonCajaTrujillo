from typing import Protocol
from uuid import UUID

from core.modules.user.domain.value_objects import Role


class UserRoleRepositoryPort(Protocol):
    async def get_role(self, user_id: UUID) -> Role | None: ...

    async def set_role(self, user_id: UUID, role: Role) -> None: ...
