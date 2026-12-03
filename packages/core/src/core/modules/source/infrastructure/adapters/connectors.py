from collections.abc import Mapping
from typing import Any

from core.modules.source.domain.entities import SourceType
from core.shared.application.ports import ObjectStoragePort
from core.shared.domain.errors import ValidationError

SAMPLE_CSV = (
    b"id,age,income,segment\n"
    b"1,34,52000,a\n2,45,61000,b\n3,29,,a\n3,29,,a\n4,52,87000,b\n"
    b"5,41,73000,b\n6,23,38000,a\n7,38,56000,a\n8,60,95000,b\n9,31,49000,a\n"
)


class FileCsvConnector:
    """Reads a CSV that already sits in the bucket (``config["path"]``, for example an upload)."""

    source_type = SourceType.FILE

    def __init__(self, storage: ObjectStoragePort) -> None:
        self._storage = storage

    async def fetch_csv(self, config: Mapping[str, Any], credentials: Mapping[str, Any]) -> bytes:
        path = config.get("path")
        if not isinstance(path, str) or not path.endswith(".csv") or ".." in path.split("/"):
            raise ValidationError(
                "A file source needs config.path pointing to a .csv in the bucket"
            )
        return await self._storage.download(path)


class SampleDataConnector:
    """STUB for api, database and scraping sources: returns a small built-in sample table.

    Replace with a real adapter per type; the ``SourceConnectorPort`` contract stays the same.
    """

    def __init__(self, source_type: SourceType) -> None:
        self.source_type = source_type

    async def fetch_csv(self, config: Mapping[str, Any], credentials: Mapping[str, Any]) -> bytes:
        return SAMPLE_CSV
