from core.modules.model_registry.domain.entities import Model, ModelStage, ModelVersion
from core.modules.model_registry.infrastructure.persistence.sqlalchemy.models import (
    ModelModel,
    ModelVersionModel,
)


def model_to_domain(m: ModelModel) -> Model:
    return Model(m.id, m.name, m.description, m.created_by, m.created_at, m.updated_at)


def model_write(m: ModelModel, d: Model) -> None:
    m.id = d.id
    m.name = d.name
    m.description = d.description
    m.created_by = d.created_by
    m.created_at = d.created_at
    m.updated_at = d.updated_at


def version_to_domain(m: ModelVersionModel) -> ModelVersion:
    return ModelVersion(
        id=m.id,
        model_id=m.model_id,
        version=m.version,
        stage=ModelStage(m.stage),
        algorithm=m.algorithm,
        training_job_id=m.training_job_id,
        dataset_version_id=m.dataset_version_id,
        metrics=m.metrics,
        artifact_path=m.artifact_path,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def version_write(m: ModelVersionModel, v: ModelVersion) -> None:
    m.id = v.id
    m.model_id = v.model_id
    m.version = v.version
    m.stage = v.stage.value
    m.algorithm = v.algorithm
    m.training_job_id = v.training_job_id
    m.dataset_version_id = v.dataset_version_id
    m.metrics = dict(v.metrics)
    m.artifact_path = v.artifact_path
    m.created_at = v.created_at
    m.updated_at = v.updated_at
