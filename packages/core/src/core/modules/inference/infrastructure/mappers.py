from core.modules.inference.domain.entities import PredictionBatch
from core.modules.inference.infrastructure.persistence.sqlalchemy.models import (
    PredictionBatchModel,
)
from core.shared.domain.run_status import RunStatus


def to_domain(m: PredictionBatchModel) -> PredictionBatch:
    return PredictionBatch(
        id=m.id,
        model_version_id=m.model_version_id,
        dataset_version_id=m.dataset_version_id,
        job_id=m.job_id,
        status=RunStatus(m.status),
        output_path=m.output_path,
        row_count=m.row_count,
        error=m.error,
        created_by=m.created_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def write(m: PredictionBatchModel, b: PredictionBatch) -> None:
    m.id = b.id
    m.model_version_id = b.model_version_id
    m.dataset_version_id = b.dataset_version_id
    m.job_id = b.job_id
    m.status = b.status.value
    m.output_path = b.output_path
    m.row_count = b.row_count
    m.error = b.error
    m.created_by = b.created_by
    m.created_at = b.created_at
    m.updated_at = b.updated_at
