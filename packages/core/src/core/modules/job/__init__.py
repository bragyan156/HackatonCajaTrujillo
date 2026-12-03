"""Job module: generic tracking of background work. Public API only."""

from core.modules.job.application.ports import JobRepositoryPort
from core.modules.job.application.services import JobService
from core.modules.job.domain.entities import Job, JobStatus, JobType
from core.modules.job.domain.errors import InvalidJobTransitionError, JobNotFoundError
from core.modules.job.infrastructure.persistence.sqlalchemy import SqlAlchemyJobRepository

__all__ = [
    "InvalidJobTransitionError",
    "Job",
    "JobNotFoundError",
    "JobRepositoryPort",
    "JobService",
    "JobStatus",
    "JobType",
    "SqlAlchemyJobRepository",
]
