"""Raw ingestion module: download public source files and keep them unmodified.

Files land in ``<root>/<agency>/<YYYY-MM-DD>/`` and are listed in ``<root>/manifest.csv``.
Public API only.
"""

from core.modules.raw_ingestion.application.ports import (
    RawFetcherPort,
    RawInboxPort,
    RawManifestPort,
    RawStorePort,
)
from core.modules.raw_ingestion.application.services import RawIngestionService
from core.modules.raw_ingestion.domain.catalog import DEFAULT_CATALOG
from core.modules.raw_ingestion.domain.entities import (
    AcquisitionMethod,
    FetchedFile,
    FetchKind,
    IngestionOutcome,
    OutcomeStatus,
    RawFileRecord,
    RawFormat,
    RawSourceSpec,
)
from core.modules.raw_ingestion.domain.errors import RawFileInvalidError, UnknownRawSourceError
from core.modules.raw_ingestion.infrastructure.adapters import (
    CsvManifest,
    HttpxRawFetcher,
    LocalInbox,
    LocalRawStore,
)

__all__ = [
    "DEFAULT_CATALOG",
    "AcquisitionMethod",
    "CsvManifest",
    "FetchKind",
    "FetchedFile",
    "HttpxRawFetcher",
    "IngestionOutcome",
    "LocalInbox",
    "LocalRawStore",
    "OutcomeStatus",
    "RawFetcherPort",
    "RawFileInvalidError",
    "RawFileRecord",
    "RawFormat",
    "RawInboxPort",
    "RawIngestionService",
    "RawManifestPort",
    "RawSourceSpec",
    "RawStorePort",
    "UnknownRawSourceError",
]
