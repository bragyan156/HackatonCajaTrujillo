from collections.abc import Callable, Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import Select, select

from core.shared.infrastructure.db.session import SessionFactory


class EntityStore[M, E]:
    """Generic add/get/update/list for one ORM model <-> domain entity pair.

    ``to_domain`` and ``write`` are the mapper functions of the owning module, so ORM models
    never leave the module's infrastructure package. Each call runs its own transaction.
    """

    def __init__(
        self,
        session_factory: SessionFactory,
        model_cls: type[M],
        to_domain: Callable[[M], E],
        write: Callable[[M, E], None],
    ) -> None:
        self._session_factory = session_factory
        self._model_cls = model_cls
        self._to_domain = to_domain
        self._write = write

    @property
    def model_cls(self) -> type[M]:
        return self._model_cls

    async def add(self, entity: E) -> E:
        model = self._model_cls()
        self._write(model, entity)
        async with self._session_factory() as session, session.begin():
            session.add(model)
        return entity

    async def get(self, entity_id: UUID) -> E | None:
        async with self._session_factory() as session:
            model = await session.get(self._model_cls, entity_id)
            return self._to_domain(model) if model is not None else None

    async def update(self, entity: E, entity_id: UUID) -> E:
        async with self._session_factory() as session, session.begin():
            model = await session.get(self._model_cls, entity_id)
            if model is None:
                raise LookupError(f"{self._model_cls.__name__} {entity_id} not found")
            self._write(model, entity)
        return entity

    async def select_all(self, stmt: Select[Any]) -> Sequence[E]:
        async with self._session_factory() as session:
            return [self._to_domain(m) for m in (await session.scalars(stmt)).all()]

    async def select_one(self, stmt: Select[Any]) -> E | None:
        async with self._session_factory() as session:
            model = (await session.scalars(stmt)).first()
            return self._to_domain(model) if model is not None else None

    def query(self) -> Select[tuple[M]]:
        return select(self._model_cls)


class RunStore[M, E](EntityStore[M, E]):
    """``EntityStore`` for job-linked run records (``id``, ``job_id``, ``created_at`` columns)."""

    async def get_by_job_id(self, job_id: UUID) -> E | None:
        model: Any = self.model_cls
        return await self.select_one(self.query().where(model.job_id == job_id))

    async def update_run(self, entity: E) -> E:
        entity_id: UUID = getattr(entity, "id")  # noqa: B009
        return await self.update(entity, entity_id)

    async def list_recent(self) -> list[E]:
        model: Any = self.model_cls
        return list(await self.select_all(self.query().order_by(model.created_at.desc())))
