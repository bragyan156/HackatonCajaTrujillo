from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.dataset.application.ports import (
    DatasetRepositoryPort,
    DatasetVersionRepositoryPort,
)
from core.modules.dataset.domain.entities import Dataset, DatasetDetail, DatasetVersion
from core.modules.dataset.domain.errors import DatasetNotFoundError, DuplicateDatasetError
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import ClockPort, IdGeneratorPort
from core.shared.domain.errors import ValidationError


class DatasetService:
    def __init__(
        self,
        datasets: DatasetRepositoryPort,
        versions: DatasetVersionRepositoryPort,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._datasets = datasets
        self._versions = versions
        self._clock = clock
        self._ids = ids

    async def create_dataset(
        self, actor: Principal, name: str, description: str | None = None
    ) -> Dataset:
        actor.require_role(*WRITER_ROLES)
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Dataset name must not be blank")
        if await self._datasets.get_by_name(clean_name) is not None:
            raise DuplicateDatasetError(clean_name)
        now = self._clock.now()
        return await self._datasets.add(
            Dataset(
                id=self._ids.new_id(),
                name=clean_name,
                description=description.strip() or None if description else None,
                created_by=actor.user_id,
                created_at=now,
                updated_at=now,
            )
        )

    async def list_datasets(self) -> list[Dataset]:
        return await self._datasets.list()

    async def get_dataset_detail(self, dataset_id: UUID) -> DatasetDetail:
        dataset = await self._require_dataset(dataset_id)
        versions = await self._versions.list_for_dataset(dataset_id)
        return DatasetDetail(dataset=dataset, versions=tuple(versions))

    async def get_dataset(self, dataset_id: UUID) -> Dataset:
        return await self._require_dataset(dataset_id)

    async def list_versions(self, dataset_id: UUID) -> list[DatasetVersion]:
        await self._require_dataset(dataset_id)
        return await self._versions.list_for_dataset(dataset_id)

    async def _require_dataset(self, dataset_id: UUID) -> Dataset:
        dataset = await self._datasets.get(dataset_id)
        if dataset is None:
            raise DatasetNotFoundError(dataset_id)
        return dataset
