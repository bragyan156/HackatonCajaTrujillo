from core.modules.extraction.domain.entities import ExtractionRun
from core.modules.extraction.infrastructure.persistence.sqlalchemy.models import (
    ExtractionRunModel,
)
from core.shared.domain.run_status import RunStatus


def to_domain(m: ExtractionRunModel) -> ExtractionRun:
    return ExtractionRun(
        id=m.id,
        source_id=m.source_id,
        dataset_id=m.dataset_id,
        job_id=m.job_id,
        dataset_version_id=m.dataset_version_id,
        status=RunStatus(m.status),
        row_count=m.row_count,
        error=m.error,
        started_at=m.started_at,
        finished_at=m.finished_at,
        created_by=m.created_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def write(m: ExtractionRunModel, r: ExtractionRun) -> None:
    m.id = r.id
    m.source_id = r.source_id
    m.dataset_id = r.dataset_id
    m.job_id = r.job_id
    m.dataset_version_id = r.dataset_version_id
    m.status = r.status.value
    m.row_count = r.row_count
    m.error = r.error
    m.started_at = r.started_at
    m.finished_at = r.finished_at
    m.created_by = r.created_by
    m.created_at = r.created_at
    m.updated_at = r.updated_at
