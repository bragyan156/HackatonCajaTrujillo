from core.modules.dataset.domain.entities import Dataset, DatasetVersion
from core.modules.dataset.domain.value_objects import (
    Checksum,
    ColumnSchema,
    DatasetStage,
    SchemaSnapshot,
    StoragePath,
)
from core.modules.dataset.infrastructure.persistence.sqlalchemy.models import (
    DatasetModel,
    DatasetVersionModel,
)


def dataset_to_domain(model: DatasetModel, latest_version: int | None) -> Dataset:
    return Dataset(
        id=model.id,
        name=model.name,
        description=model.description,
        created_by=model.created_by,
        created_at=model.created_at,
        updated_at=model.updated_at,
        latest_version=latest_version,
    )


def dataset_to_model(dataset: Dataset) -> DatasetModel:
    return DatasetModel(
        id=dataset.id,
        name=dataset.name,
        description=dataset.description,
        created_by=dataset.created_by,
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


def schema_to_json(schema: SchemaSnapshot) -> dict[str, object]:
    return {
        "columns": [
            {"name": c.name, "dtype": c.dtype, "nullable": c.nullable} for c in schema.columns
        ]
    }


def schema_from_json(data: dict[str, object]) -> SchemaSnapshot:
    columns = data.get("columns", [])
    assert isinstance(columns, list)
    return SchemaSnapshot(
        tuple(ColumnSchema(c["name"], c["dtype"], bool(c["nullable"])) for c in columns)
    )


def version_to_domain(model: DatasetVersionModel) -> DatasetVersion:
    return DatasetVersion(
        id=model.id,
        dataset_id=model.dataset_id,
        version=model.version,
        stage=DatasetStage(model.stage),
        parent_version_id=model.parent_version_id,
        schema_snapshot=schema_from_json(model.schema_snapshot),
        row_count=model.row_count,
        checksum=Checksum(model.checksum),
        storage_path=StoragePath(model.storage_path),
        quality_report=model.quality_report,
        created_at=model.created_at,
    )


def version_to_model(version: DatasetVersion) -> DatasetVersionModel:
    return DatasetVersionModel(
        id=version.id,
        dataset_id=version.dataset_id,
        version=version.version,
        stage=version.stage.value,
        parent_version_id=version.parent_version_id,
        schema_snapshot=schema_to_json(version.schema_snapshot),
        row_count=version.row_count,
        checksum=version.checksum.value,
        storage_path=version.storage_path.value,
        quality_report=dict(version.quality_report) if version.quality_report is not None else None,
        created_at=version.created_at,
        updated_at=version.created_at,
    )
