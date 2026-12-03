from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


DEFAULT_ROLE = Role.VIEWER
WRITER_ROLES: tuple[Role, ...] = (Role.ADMIN, Role.ANALYST)
