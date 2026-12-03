from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from core.modules.dataset import ColumnSchema as DomainColumnSchema
from core.modules.dataset import (
    Dataset,
    DatasetDetail,
    DatasetVersion,
    TablePreview,
    VersionDiff,
)
from core.shared.application.ports import SignedUpload


class ColumnSchema(BaseModel):
    name: str
    dtype: str
    nullable: bool

    @classmethod
    def from_domain(cls, column: DomainColumnSchema) -> "ColumnSchema":
        return cls(name=column.name, dtype=column.dtype, nullable=column.nullable)


class SchemaSnapshot(BaseModel):
    columns: list[ColumnSchema]


class DatasetCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class UploadUrlIn(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=255)


class VersionCreateIn(BaseModel):
    storage_path: str = Field(min_length=1, max_length=1024)


class DatasetOut(BaseModel):
    id: UUID
    name: str
    description: str | None
    created_by: UUID | None
    latest_version: int | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, dataset: Dataset) -> "DatasetOut":
        return cls(
            id=dataset.id,
            name=dataset.name,
            description=dataset.description,
            created_by=dataset.created_by,
            latest_version=dataset.latest_version,
            created_at=dataset.created_at,
            updated_at=dataset.updated_at,
        )


class DatasetVersionOut(BaseModel):
    id: UUID
    dataset_id: UUID
    version: int
    stage: Literal["raw", "cleaned", "features"]
    parent_version_id: UUID | None
    schema_snapshot: SchemaSnapshot
    row_count: int
    checksum: str
    storage_path: str
    quality_report: dict[str, Any] | None
    created_at: datetime

    @classmethod
    def from_domain(cls, version: DatasetVersion) -> "DatasetVersionOut":
        return cls(
            id=version.id,
            dataset_id=version.dataset_id,
            version=version.version,
            stage=version.stage.value,
            parent_version_id=version.parent_version_id,
            schema_snapshot=SchemaSnapshot(
                columns=[ColumnSchema.from_domain(c) for c in version.schema_snapshot.columns]
            ),
            row_count=version.row_count,
            checksum=version.checksum.value,
            storage_path=version.storage_path.value,
            quality_report=dict(version.quality_report) if version.quality_report else None,
            created_at=version.created_at,
        )


class DatasetDetailOut(DatasetOut):
    versions: list[DatasetVersionOut]

    @classmethod
    def from_detail(cls, detail: DatasetDetail) -> "DatasetDetailOut":
        base = DatasetOut.from_domain(detail.dataset)
        return cls(
            **base.model_dump(),
            versions=[DatasetVersionOut.from_domain(v) for v in detail.versions],
        )


class UploadUrlOut(BaseModel):
    path: str
    signed_url: str
    token: str

    @classmethod
    def from_domain(cls, upload: SignedUpload) -> "UploadUrlOut":
        return cls(path=upload.path, signed_url=upload.signed_url, token=upload.token)


class ColumnChange(BaseModel):
    name: str
    from_dtype: str
    to_dtype: str


class VersionDiffOut(BaseModel):
    from_version_id: UUID
    to_version_id: UUID
    added_columns: list[ColumnSchema]
    removed_columns: list[ColumnSchema]
    changed_columns: list[ColumnChange]
    row_count_delta: int

    @classmethod
    def from_domain(cls, diff: VersionDiff) -> "VersionDiffOut":
        return cls(
            from_version_id=diff.from_version_id,
            to_version_id=diff.to_version_id,
            added_columns=[ColumnSchema.from_domain(c) for c in diff.added_columns],
            removed_columns=[ColumnSchema.from_domain(c) for c in diff.removed_columns],
            changed_columns=[
                ColumnChange(name=c.name, from_dtype=c.from_dtype, to_dtype=c.to_dtype)
                for c in diff.changed_columns
            ],
            row_count_delta=diff.row_count_delta,
        )


class VersionPreviewOut(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]

    @classmethod
    def from_domain(cls, preview: TablePreview) -> "VersionPreviewOut":
        return cls(columns=list(preview.columns), rows=[dict(r) for r in preview.rows])
