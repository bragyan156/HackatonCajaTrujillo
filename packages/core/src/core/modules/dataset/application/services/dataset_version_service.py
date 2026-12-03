from collections.abc import Mapping
from typing import Any
from uuid import UUID

from core.modules.auth.domain.entities import Principal
from core.modules.dataset.application.ports import (
    DatasetRepositoryPort,
    DatasetVersionRepositoryPort,
    TablePreview,
    TabularFilePort,
)
from core.modules.dataset.domain.entities import DatasetVersion
from core.modules.dataset.domain.errors import DatasetNotFoundError, DatasetVersionNotFoundError
from core.modules.dataset.domain.services import VersionDiff, diff_versions
from core.modules.dataset.domain.value_objects import (
    Checksum,
    DatasetStage,
    SchemaSnapshot,
    StoragePath,
)
from core.modules.user.domain.value_objects import WRITER_ROLES
from core.shared.application.ports import (
    ClockPort,
    IdGeneratorPort,
    ObjectStoragePort,
    SignedUpload,
)
from core.shared.domain.errors import NotFoundError, ValidationError

PARQUET_CONTENT_TYPE = "application/vnd.apache.parquet"
MAX_PREVIEW_ROWS = 500


class DatasetVersionService:
    def __init__(
        self,
        datasets: DatasetRepositoryPort,
        versions: DatasetVersionRepositoryPort,
        storage: ObjectStoragePort,
        tabular: TabularFilePort,
        clock: ClockPort,
        ids: IdGeneratorPort,
    ) -> None:
        self._datasets = datasets
        self._versions = versions
        self._storage = storage
        self._tabular = tabular
        self._clock = clock
        self._ids = ids

    async def request_upload_url(
        self, actor: Principal, dataset_id: UUID, filename: str
    ) -> SignedUpload:
        actor.require_role(*WRITER_ROLES)
        await self._require_dataset(dataset_id)
        if not filename.strip().lower().endswith(".csv"):
            raise ValidationError("Only .csv files can be uploaded")
        path = StoragePath.raw_upload(dataset_id, self._ids.new_id())
        return await self._storage.create_signed_upload_url(path.value)

    async def create_version_from_upload(
        self, actor: Principal, dataset_id: UUID, storage_path: str
    ) -> DatasetVersion:
        actor.require_role(*WRITER_ROLES)
        await self._require_dataset(dataset_id)
        if not StoragePath.is_upload_path(storage_path, dataset_id):
            raise ValidationError("storage_path must be an uploaded .csv of this dataset")
        upload = StoragePath(storage_path)
        if not await self._storage.exists(upload.value):
            raise NotFoundError(f"Uploaded file {upload.value} not found")

        csv = await self._storage.download(upload.value)
        return await self.register_csv(dataset_id, csv)

    async def register_csv(
        self,
        dataset_id: UUID,
        csv: bytes,
        *,
        storage_path: StoragePath | None = None,
    ) -> DatasetVersion:
        """Convert CSV bytes to parquet and register them as a new raw version.

        Internal entry point (no role check) used by ingestion and extraction.
        """
        conversion = await self._tabular.csv_to_parquet(csv)
        return await self.register_version(
            dataset_id=dataset_id,
            parquet=conversion.parquet,
            schema=conversion.schema,
            row_count=conversion.row_count,
            stage=DatasetStage.RAW,
            storage_path=storage_path,
        )

    async def register_version(
        self,
        *,
        dataset_id: UUID,
        parquet: bytes,
        schema: SchemaSnapshot,
        row_count: int,
        stage: DatasetStage,
        version_id: UUID | None = None,
        parent_version_id: UUID | None = None,
        quality_report: Mapping[str, Any] | None = None,
        storage_path: StoragePath | None = None,
    ) -> DatasetVersion:
        """The single path that stores parquet bytes and records an immutable version."""
        await self._require_dataset(dataset_id)
        new_id = version_id or self._ids.new_id()
        target = storage_path or StoragePath.raw_version(dataset_id, new_id)
        await self._storage.upload(target.value, parquet, content_type=PARQUET_CONTENT_TYPE)
        return await self._versions.add(
            DatasetVersion(
                id=new_id,
                dataset_id=dataset_id,
                version=await self._versions.next_version_number(dataset_id),
                stage=stage,
                parent_version_id=parent_version_id,
                schema_snapshot=schema,
                row_count=row_count,
                checksum=Checksum.of(parquet),
                storage_path=target,
                quality_report=quality_report,
                created_at=self._clock.now(),
            )
        )

    async def get_version(self, version_id: UUID) -> DatasetVersion:
        version = await self._versions.get(version_id)
        if version is None:
            raise DatasetVersionNotFoundError(version_id)
        return version

    async def read_data(self, version: DatasetVersion) -> bytes:
        """The stored parquet bytes of a version."""
        return await self._storage.download(version.storage_path.value)

    async def preview(self, dataset_id: UUID, version_id: UUID, limit: int = 50) -> TablePreview:
        if not 1 <= limit <= MAX_PREVIEW_ROWS:
            raise ValidationError(f"limit must be between 1 and {MAX_PREVIEW_ROWS}")
        version = await self._require_version(dataset_id, version_id)
        parquet = await self._storage.download(version.storage_path.value)
        return await self._tabular.preview(parquet, limit)

    async def diff(
        self, dataset_id: UUID, from_version_id: UUID, to_version_id: UUID
    ) -> VersionDiff:
        old = await self._require_version(dataset_id, from_version_id)
        new = await self._require_version(dataset_id, to_version_id)
        return diff_versions(old, new)

    async def _require_dataset(self, dataset_id: UUID) -> None:
        if await self._datasets.get(dataset_id) is None:
            raise DatasetNotFoundError(dataset_id)

    async def _require_version(self, dataset_id: UUID, version_id: UUID) -> DatasetVersion:
        await self._require_dataset(dataset_id)
        version = await self._versions.get(version_id)
        if version is None or version.dataset_id != dataset_id:
            raise DatasetVersionNotFoundError(version_id)
        return version
