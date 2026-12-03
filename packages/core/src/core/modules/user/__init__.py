"""User module: roles.

Public API only; ORM models are never exported.
"""

from core.modules.user.application.ports import UserRoleRepositoryPort
from core.modules.user.application.services import UserService
from core.modules.user.domain.value_objects import DEFAULT_ROLE, WRITER_ROLES, Role
from core.modules.user.infrastructure.persistence.sqlalchemy import SqlAlchemyUserRoleRepository

__all__ = [
    "DEFAULT_ROLE",
    "WRITER_ROLES",
    "Role",
    "SqlAlchemyUserRoleRepository",
    "UserRoleRepositoryPort",
    "UserService",
]
