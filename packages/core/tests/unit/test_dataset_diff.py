from datetime import UTC, datetime
from uuid import UUID

from core.modules.dataset.domain.entities import DatasetVersion
from core.modules.dataset.domain.services import diff_versions
from core.modules.dataset.domain.value_objects import (
    Checksum,
    ColumnSchema,
    DatasetStage,
    SchemaSnapshot,
    StoragePath,
)


def version(n: int, columns: list[ColumnSchema], rows: int) -> DatasetVersion:
    return DatasetVersion(
        id=UUID(int=n),
        dataset_id=UUID(int=1),
        version=n,
        stage=DatasetStage.RAW,
        parent_version_id=None,
        schema_snapshot=SchemaSnapshot(tuple(columns)),
        row_count=rows,
        checksum=Checksum.of(b"x"),
        storage_path=StoragePath(f"raw/{UUID(int=1)}/{UUID(int=n)}.parquet"),
        quality_report=None,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_diff_reports_added_removed_and_changed_columns_and_row_delta() -> None:
    old = version(
        1,
        [ColumnSchema("a", "Int64", False), ColumnSchema("b", "String", True)],
        10,
    )
    new = version(
        2,
        [ColumnSchema("a", "Float64", False), ColumnSchema("c", "Int64", True)],
        7,
    )
    diff = diff_versions(old, new)
    assert diff.from_version_id == old.id and diff.to_version_id == new.id
    assert [c.name for c in diff.added_columns] == ["c"]
    assert [c.name for c in diff.removed_columns] == ["b"]
    assert [(c.name, c.from_dtype, c.to_dtype) for c in diff.changed_columns] == [
        ("a", "Int64", "Float64")
    ]
    assert diff.row_count_delta == -3


def test_diff_of_identical_schemas_is_empty() -> None:
    cols = [ColumnSchema("a", "Int64", False)]
    diff = diff_versions(version(1, cols, 5), version(2, cols, 5))
    assert not diff.added_columns and not diff.removed_columns and not diff.changed_columns
    assert diff.row_count_delta == 0
