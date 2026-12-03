from core.modules.training.domain.entities import Algorithm, TrainingJob
from core.modules.training.infrastructure.persistence.sqlalchemy.models import TrainingJobModel
from core.shared.domain.run_status import RunStatus


def to_domain(m: TrainingJobModel) -> TrainingJob:
    return TrainingJob(
        id=m.id,
        dataset_version_id=m.dataset_version_id,
        target_column=m.target_column,
        algorithm=Algorithm(m.algorithm),
        hyperparameters=m.hyperparameters,
        job_id=m.job_id,
        status=RunStatus(m.status),
        metrics=m.metrics,
        error=m.error,
        created_by=m.created_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def write(m: TrainingJobModel, t: TrainingJob) -> None:
    m.id = t.id
    m.dataset_version_id = t.dataset_version_id
    m.target_column = t.target_column
    m.algorithm = t.algorithm.value
    m.hyperparameters = dict(t.hyperparameters)
    m.job_id = t.job_id
    m.status = t.status.value
    m.metrics = dict(t.metrics) if t.metrics is not None else None
    m.error = t.error
    m.created_by = t.created_by
    m.created_at = t.created_at
    m.updated_at = t.updated_at
