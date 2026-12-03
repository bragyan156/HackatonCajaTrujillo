from uuid import UUID

from core.shared.domain.errors import ConflictError, NotFoundError


class JobNotFoundError(NotFoundError):
    def __init__(self, job_id: UUID) -> None:
        super().__init__(f"Job {job_id} not found")


class InvalidJobTransitionError(ConflictError):
    default_code = "invalid_job_transition"
