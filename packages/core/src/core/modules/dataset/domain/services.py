from dataclasses import dataclass
from uuid import UUID

from core.modules.dataset.domain.entities import DatasetVersion
from core.modules.dataset.domain.value_objects import ColumnSchema


@dataclass(frozen=True, slots=True)
class ColumnChange:
    name: str
    from_dtype: str
    to_dtype: str


@dataclass(frozen=True, slots=True)
class VersionDiff:
    from_version_id: UUID
    to_version_id: UUID
    added_columns: tuple[ColumnSchema, ...]
    removed_columns: tuple[ColumnSchema, ...]
    changed_columns: tuple[ColumnChange, ...]
    row_count_delta: int


def diff_versions(old: DatasetVersion, new: DatasetVersion) -> VersionDiff:
    """Pure comparison of two versions' schemas and row counts."""
    before = {c.name: c for c in old.schema_snapshot.columns}
    after = {c.name: c for c in new.schema_snapshot.columns}
    return VersionDiff(
        from_version_id=old.id,
        to_version_id=new.id,
        added_columns=tuple(c for n, c in after.items() if n not in before),
        removed_columns=tuple(c for n, c in before.items() if n not in after),
        changed_columns=tuple(
            ColumnChange(n, before[n].dtype, c.dtype)
            for n, c in after.items()
            if n in before and before[n].dtype != c.dtype
        ),
        row_count_delta=new.row_count - old.row_count,
    )
