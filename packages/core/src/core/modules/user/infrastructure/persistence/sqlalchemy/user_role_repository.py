from uuid import UUID

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert

from core.modules.user.domain.value_objects import Role
from core.modules.user.infrastructure.persistence.sqlalchemy.models import UserRoleModel
from core.shared.infrastructure.db import SessionFactory


class SqlAlchemyUserRoleRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    async def get_role(self, user_id: UUID) -> Role | None:
        async with self._session_factory() as session:
            row = await session.get(UserRoleModel, user_id)
            return Role(row.role) if row else None

    async def set_role(self, user_id: UUID, role: Role) -> None:
        stmt = insert(UserRoleModel).values(user_id=user_id, role=role.value)
        stmt = stmt.on_conflict_do_update(
            index_elements=[UserRoleModel.user_id],
            set_={"role": role.value, "updated_at": func.now()},
        )
        async with self._session_factory() as session, session.begin():
            await session.execute(stmt)
