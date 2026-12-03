from uuid import UUID

from sqlalchemy.exc import IntegrityError

from core.modules.source.domain.entities import Source
from core.modules.source.domain.errors import DuplicateSourceError
from core.modules.source.infrastructure.mappers import to_domain, write
from core.modules.source.infrastructure.persistence.sqlalchemy.models import SourceModel
from core.shared.infrastructure.db import SessionFactory
from core.shared.infrastructure.db.store import EntityStore


class SqlAlchemySourceRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._store = EntityStore(session_factory, SourceModel, to_domain, write)

    async def add(self, source: Source) -> Source:
        try:
            return await self._store.add(source)
        except IntegrityError as exc:
            raise DuplicateSourceError(source.name) from exc

    async def get(self, source_id: UUID) -> Source | None:
        return await self._store.get(source_id)

    async def get_by_name(self, name: str) -> Source | None:
        return await self._store.select_one(self._store.query().where(SourceModel.name == name))

    async def list(self) -> list[Source]:
        stmt = self._store.query().order_by(SourceModel.created_at.desc())
        return list(await self._store.select_all(stmt))
