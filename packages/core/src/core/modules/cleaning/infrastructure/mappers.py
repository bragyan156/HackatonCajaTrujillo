from core.modules.cleaning.domain.entities import (
    CleaningPipeline,
    CleaningRun,
    CleaningStep,
    StepType,
)
from core.modules.cleaning.infrastructure.persistence.sqlalchemy.models import (
    CleaningPipelineModel,
    CleaningRunModel,
)
from core.shared.domain.run_status import RunStatus


def pipeline_to_domain(m: CleaningPipelineModel) -> CleaningPipeline:
    return CleaningPipeline(
        id=m.id,
        name=m.name,
        dataset_id=m.dataset_id,
        steps=tuple(CleaningStep(StepType(s["type"]), s.get("params", {})) for s in m.steps),
        created_by=m.created_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def pipeline_write(m: CleaningPipelineModel, p: CleaningPipeline) -> None:
    m.id = p.id
    m.name = p.name
    m.dataset_id = p.dataset_id
    m.steps = [{"type": s.type.value, "params": dict(s.params)} for s in p.steps]
    m.created_by = p.created_by
    m.created_at = p.created_at
    m.updated_at = p.updated_at


def run_to_domain(m: CleaningRunModel) -> CleaningRun:
    return CleaningRun(
        id=m.id,
        pipeline_id=m.pipeline_id,
        input_version_id=m.input_version_id,
        output_version_id=m.output_version_id,
        job_id=m.job_id,
        status=RunStatus(m.status),
        quality_report=m.quality_report,
        error=m.error,
        created_by=m.created_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def run_write(m: CleaningRunModel, r: CleaningRun) -> None:
    m.id = r.id
    m.pipeline_id = r.pipeline_id
    m.input_version_id = r.input_version_id
    m.output_version_id = r.output_version_id
    m.job_id = r.job_id
    m.status = r.status.value
    m.quality_report = dict(r.quality_report) if r.quality_report is not None else None
    m.error = r.error
    m.created_by = r.created_by
    m.created_at = r.created_at
    m.updated_at = r.updated_at
