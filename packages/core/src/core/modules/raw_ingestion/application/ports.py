from datetime import date
from typing import Protocol

from core.modules.raw_ingestion.domain.entities import FetchedFile, RawFileRecord, RawSourceSpec


class RawFetcherPort(Protocol):
    """Downloads an automatic source to a local staging file (streaming, hashing as it goes)."""

    async def fetch(self, spec: RawSourceSpec) -> FetchedFile: ...


class RawInboxPort(Protocol):
    """Files a person downloaded by hand for MANUAL sources."""

    def find(self, spec: RawSourceSpec) -> FetchedFile | None: ...


class RawStorePort(Protocol):
    """Where raw files live, unmodified: ``<agency>/<YYYY-MM-DD>/<file_name>``."""

    def save(self, fetched: FetchedFile, spec: RawSourceSpec, day: date, *, move: bool) -> str:
        """Store the file and return its path relative to the store root."""
        ...

    def discard(self, fetched: FetchedFile) -> None:
        """Drop a staged download that will not be stored."""
        ...


class RawManifestPort(Protocol):
    def list(self) -> list[RawFileRecord]: ...

    def append(self, record: RawFileRecord) -> None: ...
