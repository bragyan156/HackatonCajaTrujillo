import hashlib
import re
from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from core.shared.domain.errors import ValidationError

_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")


class DatasetStage(StrEnum):
    RAW = "raw"
    CLEANED = "cleaned"
    FEATURES = "features"


@dataclass(frozen=True, slots=True)
class ColumnSchema:
    name: str
    dtype: str
    nullable: bool


@dataclass(frozen=True, slots=True)
class SchemaSnapshot:
    columns: tuple[ColumnSchema, ...]


@dataclass(frozen=True, slots=True)
class Checksum:
    """sha256 hex digest of the stored parquet bytes."""

    value: str

    def __post_init__(self) -> None:
        if not _SHA256_HEX.match(self.value):
            raise ValidationError("Checksum must be a lowercase sha256 hex digest")

    @classmethod
    def of(cls, data: bytes) -> "Checksum":
        return cls(hashlib.sha256(data).hexdigest())


@dataclass(frozen=True, slots=True)
class StoragePath:
    """A path inside the private bucket, such as ``raw/{dataset_id}/{version_id}.parquet``."""

    value: str

    def __post_init__(self) -> None:
        if not self.value or self.value.startswith("/") or ".." in self.value.split("/"):
            raise ValidationError(f"Invalid storage path: {self.value!r}")

    @classmethod
    def raw_upload(cls, dataset_id: UUID, upload_id: UUID) -> "StoragePath":
        return cls(f"raw/{dataset_id}/uploads/{upload_id}.csv")

    @classmethod
    def raw_version(cls, dataset_id: UUID, version_id: UUID) -> "StoragePath":
        return cls(f"raw/{dataset_id}/{version_id}.parquet")

    @classmethod
    def clean_version(cls, dataset_id: UUID, version_id: UUID) -> "StoragePath":
        return cls(f"clean/{dataset_id}/{version_id}.parquet")

    @classmethod
    def extraction_output(cls, dataset_id: UUID, run_id: UUID) -> "StoragePath":
        return cls(f"raw/{dataset_id}/{run_id}.parquet")

    @classmethod
    def quality_report(cls, dataset_id: UUID, version_id: UUID) -> "StoragePath":
        return cls(f"reports/{dataset_id}/{version_id}/quality.json")

    @staticmethod
    def is_upload_path(value: str, dataset_id: UUID) -> bool:
        """Strict canonical form of an upload: ``raw/{dataset_id}/uploads/{uuid}.csv``."""
        return re.fullmatch(rf"raw/{dataset_id}/uploads/[0-9a-f-]{{36}}\.csv", value) is not None
