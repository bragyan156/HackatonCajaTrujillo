from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError

from core.modules.dataset.domain.entities import Dataset, DatasetVersion
from core.modules.dataset.domain.errors import DuplicateDatasetError
from core.modules.dataset.infrastructure.mappers import (
    dataset_to_domain,
    dataset_to_model,
    version_to_domain,
    version_to_model,
)
from core.modules.dataset.infrastructure.persistence.sqlalchemy.models import (
    DatasetModel,
    DatasetVersionModel,
)
from core.shared.domain.errors import ConflictError
from core.shared.infrastructure.db import SessionFactory


def _datasets_with_latest_version() -> Select[DatasetModel, int | None]:
    latest = (
        select(
            DatasetVersionModel.dataset_id.label("dataset_id"),
            func.max(DatasetVersionModel.version).label("latest"),
        )
        .group_by(DatasetVersionModel.dataset_id)
        .subquery()
    )
    return select(DatasetModel, latest.c.latest).outerjoin(
        latest, latest.c.dataset_id == DatasetModel.id
    )


class SqlAlchemyDatasetRepository:
    """Each call runs in its own short transaction."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    async def add(self, dataset: Dataset) -> Dataset:
        try:
            async with self._session_factory() as session, session.begin():
                session.add(dataset_to_model(dataset))
        except IntegrityError as exc:
            raise DuplicateDatasetError(dataset.name) from exc
        return dataset

    async def get(self, dataset_id: UUID) -> Dataset | None:
        stmt = _datasets_with_latest_version().where(DatasetModel.id == dataset_id)
        return await self._one(stmt)

    async def get_by_name(self, name: str) -> Dataset | None:
        stmt = _datasets_with_latest_version().where(DatasetModel.name == name)
        return await self._one(stmt)

    async def list(self) -> list[Dataset]:
        stmt = _datasets_with_latest_version().order_by(DatasetModel.created_at.desc())
        async with self._session_factory() as session:
            rows = (await session.execute(stmt)).all()
        return [dataset_to_domain(model, latest) for model, latest in rows]

    async def _one(self, stmt: Select[DatasetModel, int | None]) -> Dataset | None:
        async with self._session_factory() as session:
            row = (await session.execute(stmt)).first()
        return dataset_to_domain(row[0], row[1]) if row else None


class SqlAlchemyDatasetVersionRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    async def add(self, version: DatasetVersion) -> DatasetVersion:
        try:
            async with self._session_factory() as session, session.begin():
                session.add(version_to_model(version))
        except IntegrityError as exc:
            raise ConflictError(
                f"Version {version.version} of dataset {version.dataset_id} already exists"
            ) from exc
        return version

    async def get(self, version_id: UUID) -> DatasetVersion | None:
        async with self._session_factory() as session:
            model = await session.get(DatasetVersionModel, version_id)
            return version_to_domain(model) if model else None

    async def list_for_dataset(self, dataset_id: UUID) -> list[DatasetVersion]:
        stmt = (
            select(DatasetVersionModel)
            .where(DatasetVersionModel.dataset_id == dataset_id)
            .order_by(DatasetVersionModel.version.desc())
        )
        async with self._session_factory() as session:
            return [version_to_domain(m) for m in (await session.scalars(stmt)).all()]

    async def next_version_number(self, dataset_id: UUID) -> int:
        stmt = select(func.coalesce(func.max(DatasetVersionModel.version), 0)).where(
            DatasetVersionModel.dataset_id == dataset_id
        )
        async with self._session_factory() as session:
            return int((await session.scalar(stmt)) or 0) + 1
