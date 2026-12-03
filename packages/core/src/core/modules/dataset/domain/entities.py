from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from core.modules.dataset.domain.value_objects import (
    Checksum,
    DatasetStage,
    SchemaSnapshot,
    StoragePath,
)


@dataclass(frozen=True, slots=True)
class Dataset:
    id: UUID
    name: str
    description: str | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime
    latest_version: int | None = None


@dataclass(frozen=True, slots=True)
class DatasetVersion:
    """Immutable snapshot of a dataset's data. A change always creates a new version."""

    id: UUID
    dataset_id: UUID
    version: int
    stage: DatasetStage
    parent_version_id: UUID | None
    schema_snapshot: SchemaSnapshot
    row_count: int
    checksum: Checksum
    storage_path: StoragePath
    quality_report: Mapping[str, Any] | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class DatasetDetail:
    dataset: Dataset
    versions: tuple[DatasetVersion, ...]  # ordered by version, newest first
