from dataclasses import dataclass
from uuid import UUID

from core.modules.user.domain.value_objects import Role
from core.shared.domain.errors import ForbiddenError


@dataclass(frozen=True, slots=True)
class TokenClaims:
    """What the token verifier extracts from a valid access token."""

    user_id: UUID
    email: str | None


@dataclass(frozen=True, slots=True)
class Principal:
    """The authenticated caller, with the permission helpers services use."""

    user_id: UUID
    email: str | None
    role: Role

    def has_role(self, *roles: Role) -> bool:
        return self.role in roles

    def require_role(self, *roles: Role) -> None:
        if not self.has_role(*roles):
            allowed = ", ".join(r.value for r in roles)
            raise ForbiddenError(f"Requires one of the roles: {allowed}")
