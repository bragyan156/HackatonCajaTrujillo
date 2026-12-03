from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from core.modules.auth import Principal


class MeOut(BaseModel):
    id: UUID
    email: str | None
    role: Literal["admin", "analyst", "viewer"]

    @classmethod
    def from_domain(cls, principal: Principal) -> "MeOut":
        return cls(id=principal.user_id, email=principal.email, role=principal.role.value)
