from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class FetchKind(StrEnum):
    """How a file is obtained."""

    DIRECT = "direct"  # fixed URL
    FIGSHARE = "figshare"  # Figshare article API -> file download_url
    HDX = "hdx"  # HDX CKAN package_show -> resource url
    MANUAL = "manual"  # a person downloads it and drops it in the inbox


class AcquisitionMethod(StrEnum):
    AUTO = "auto"
    MANUAL = "manual"


class RawFormat(StrEnum):
    """What the validator checks after the download."""

    BINARY = "binary"  # only non-empty
    CSV_SEMICOLON = "csv_semicolon"  # header must contain ``expected_columns``
    ICEN_TXT = "icen_txt"  # '%' comments, then rows of ``year month value``


@dataclass(frozen=True, slots=True)
class RawSourceSpec:
    """One file in the raw-data catalog.

    ``url`` is the file URL for DIRECT/MANUAL, or the API endpoint for FIGSHARE/HDX,
    where ``file_name`` selects the file inside the API response.
    """

    key: str
    agency: str
    title: str
    kind: FetchKind
    url: str
    file_name: str
    license: str
    format: RawFormat = RawFormat.BINARY
    expected_columns: tuple[str, ...] = ()

    @property
    def method(self) -> AcquisitionMethod:
        return AcquisitionMethod.MANUAL if self.kind is FetchKind.MANUAL else AcquisitionMethod.AUTO


@dataclass(frozen=True, slots=True)
class FetchedFile:
    """A file staged locally, not yet stored. ``head`` is its first bytes, for validation."""

    path: str
    url: str
    size_bytes: int
    sha256: str
    head: bytes


@dataclass(frozen=True, slots=True)
class RawFileRecord:
    """One row of the manifest: a stored, unmodified raw file."""

    source_key: str
    agency: str
    file_name: str
    url: str
    retrieved_at: datetime
    size_bytes: int
    sha256: str
    license: str
    method: AcquisitionMethod
    path: str


class OutcomeStatus(StrEnum):
    STORED = "stored"  # new file, or new content for a known file
    UNCHANGED = "unchanged"  # same sha256 as already stored: not duplicated
    MISSING = "missing"  # manual source whose file is not in the inbox yet
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class IngestionOutcome:
    source_key: str
    status: OutcomeStatus
    message: str
    record: RawFileRecord | None = None
