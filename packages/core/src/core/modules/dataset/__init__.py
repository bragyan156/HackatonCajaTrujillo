"""Dataset module (reference slice).

Public API only; ORM models are never exported.
"""

from core.modules.dataset.application.ports import (
    DatasetRepositoryPort,
    DatasetVersionRepositoryPort,
    ParquetConversion,
    TablePreview,
    TabularFilePort,
)
from core.modules.dataset.application.services import DatasetService, DatasetVersionService
from core.modules.dataset.domain.entities import Dataset, DatasetDetail, DatasetVersion
from core.modules.dataset.domain.errors import (
    DatasetNotFoundError,
    DatasetVersionNotFoundError,
    DuplicateDatasetError,
    InvalidTabularFileError,
)
from core.modules.dataset.domain.services import ColumnChange, VersionDiff, diff_versions
from core.modules.dataset.domain.value_objects import (
    Checksum,
    ColumnSchema,
    DatasetStage,
    SchemaSnapshot,
    StoragePath,
)
from core.modules.dataset.infrastructure.adapters import PolarsTabularFile
from core.modules.dataset.infrastructure.persistence.sqlalchemy import (
    SqlAlchemyDatasetRepository,
    SqlAlchemyDatasetVersionRepository,
)

__all__ = [
    "Checksum",
    "ColumnChange",
    "ColumnSchema",
    "Dataset",
    "DatasetDetail",
    "DatasetNotFoundError",
    "DatasetRepositoryPort",
    "DatasetService",
    "DatasetStage",
    "DatasetVersion",
    "DatasetVersionNotFoundError",
    "DatasetVersionRepositoryPort",
    "DatasetVersionService",
    "DuplicateDatasetError",
    "InvalidTabularFileError",
    "ParquetConversion",
    "PolarsTabularFile",
    "SchemaSnapshot",
    "SqlAlchemyDatasetRepository",
    "SqlAlchemyDatasetVersionRepository",
    "StoragePath",
    "TablePreview",
    "TabularFilePort",
    "VersionDiff",
    "diff_versions",
]
