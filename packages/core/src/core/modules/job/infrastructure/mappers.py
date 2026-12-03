from core.modules.job.domain.entities import Job, JobStatus, JobType
from core.modules.job.infrastructure.persistence.sqlalchemy.models import JobModel


def to_domain(model: JobModel) -> Job:
    return Job(
        id=model.id,
        type=JobType(model.type),
        status=JobStatus(model.status),
        progress=model.progress,
        logs=tuple(model.logs),
        error=model.error,
        payload=model.payload,
        result=model.result,
        created_by=model.created_by,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def to_model(job: Job) -> JobModel:
    model = JobModel()
    apply_to_model(model, job)
    return model


def apply_to_model(model: JobModel, job: Job) -> None:
    model.id = job.id
    model.type = job.type.value
    model.status = job.status.value
    model.progress = job.progress
    model.logs = list(job.logs)
    model.error = job.error
    model.payload = dict(job.payload)
    model.result = dict(job.result) if job.result is not None else None
    model.created_by = job.created_by
    model.created_at = job.created_at
    model.updated_at = job.updated_at
