from uuid import UUID

from core.shared.domain.errors import ConflictError, NotFoundError, ValidationError


class PipelineNotFoundError(NotFoundError):
    def __init__(self, pipeline_id: UUID) -> None:
        super().__init__(f"Cleaning pipeline {pipeline_id} not found")


class CleaningRunNotFoundError(NotFoundError):
    def __init__(self, ref: UUID) -> None:
        super().__init__(f"Cleaning run for {ref} not found")


class DuplicatePipelineError(ConflictError):
    def __init__(self, name: str) -> None:
        super().__init__(f"A pipeline named {name!r} already exists for this dataset")


class InvalidCleaningStepError(ValidationError):
    default_code = "invalid_cleaning_step"
