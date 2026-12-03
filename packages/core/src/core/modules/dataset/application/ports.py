from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from core.modules.dataset.domain.entities import Dataset, DatasetVersion
from core.modules.dataset.domain.value_objects import SchemaSnapshot


class DatasetRepositoryPort(Protocol):
    async def add(self, dataset: Dataset) -> Dataset:
        """Persist a dataset; raise ``DuplicateDatasetError`` when the name is taken."""
        ...

    async def get(self, dataset_id: UUID) -> Dataset | None: ...

    async def get_by_name(self, name: str) -> Dataset | None: ...

    async def list(self) -> list[Dataset]: ...


class DatasetVersionRepositoryPort(Protocol):
    async def add(self, version: DatasetVersion) -> DatasetVersion: ...

    async def get(self, version_id: UUID) -> DatasetVersion | None: ...

    async def list_for_dataset(self, dataset_id: UUID) -> list[DatasetVersion]:
        """Versions of one dataset, newest first."""
        ...

    async def next_version_number(self, dataset_id: UUID) -> int: ...


@dataclass(frozen=True, slots=True)
class ParquetConversion:
    parquet: bytes
    schema: SchemaSnapshot
    row_count: int


@dataclass(frozen=True, slots=True)
class TablePreview:
    columns: tuple[str, ...]
    rows: Sequence[Mapping[str, Any]]


class TabularFilePort(Protocol):
    async def csv_to_parquet(self, csv: bytes) -> ParquetConversion:
        """Raise ``InvalidTabularFileError`` when the bytes are not a readable CSV."""
        ...

    async def preview(self, parquet: bytes, limit: int) -> TablePreview: ...
