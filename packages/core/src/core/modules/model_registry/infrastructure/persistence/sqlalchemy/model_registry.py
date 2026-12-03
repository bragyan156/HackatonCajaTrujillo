from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from core.modules.model_registry.domain.entities import Model, ModelStage, ModelVersion
from core.modules.model_registry.infrastructure.mappers import (
    model_to_domain,
    model_write,
    version_to_domain,
    version_write,
)
from core.modules.model_registry.infrastructure.persistence.sqlalchemy.models import (
    ModelModel,
    ModelVersionModel,
)
from core.shared.domain.errors import ConflictError
from core.shared.infrastructure.db import SessionFactory
from core.shared.infrastructure.db.store import EntityStore


class SqlAlchemyModelRegistry:
    """``ModelRegistryPort`` over the ``models`` and ``model_versions`` tables."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory
        self._models = EntityStore(session_factory, ModelModel, model_to_domain, model_write)
        self._versions = EntityStore(
            session_factory, ModelVersionModel, version_to_domain, version_write
        )

    async def add_model(self, model: Model) -> Model:
        try:
            return await self._models.add(model)
        except IntegrityError as exc:
            raise ConflictError(f"A model named {model.name!r} already exists") from exc

    async def get_model(self, model_id: UUID) -> Model | None:
        return await self._models.get(model_id)

    async def get_model_by_name(self, name: str) -> Model | None:
        return await self._models.select_one(self._models.query().where(ModelModel.name == name))

    async def list_models(self) -> list[Model]:
        stmt = self._models.query().order_by(ModelModel.created_at.desc())
        return list(await self._models.select_all(stmt))

    async def add_version(self, version: ModelVersion) -> ModelVersion:
        try:
            return await self._versions.add(version)
        except IntegrityError as exc:
            raise ConflictError(
                f"Version {version.version} of model {version.model_id} already exists"
            ) from exc

    async def get_version(self, model_id: UUID, version: int) -> ModelVersion | None:
        stmt = self._versions.query().where(
            ModelVersionModel.model_id == model_id, ModelVersionModel.version == version
        )
        return await self._versions.select_one(stmt)

    async def get_version_by_id(self, version_id: UUID) -> ModelVersion | None:
        return await self._versions.get(version_id)

    async def list_versions(self, model_id: UUID) -> list[ModelVersion]:
        stmt = (
            self._versions.query()
            .where(ModelVersionModel.model_id == model_id)
            .order_by(ModelVersionModel.version.desc())
        )
        return list(await self._versions.select_all(stmt))

    async def next_version_number(self, model_id: UUID) -> int:
        stmt = select(func.coalesce(func.max(ModelVersionModel.version), 0)).where(
            ModelVersionModel.model_id == model_id
        )
        async with self._session_factory() as session:
            return int((await session.scalar(stmt)) or 0) + 1

    async def update_versions(self, versions: Sequence[ModelVersion]) -> None:
        """One transaction; non-production versions first so the one-production index holds."""
        ordered = sorted(versions, key=lambda v: v.stage is ModelStage.PRODUCTION)
        async with self._session_factory() as session, session.begin():
            for version in ordered:
                model = await session.get(ModelVersionModel, version.id)
                if model is None:
                    raise LookupError(f"Model version {version.id} not found")
                version_write(model, version)
                await session.flush()
