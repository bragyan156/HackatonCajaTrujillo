from uuid import UUID

from core.shared.domain.errors import NotFoundError, ValidationError


class TrainingJobNotFoundError(NotFoundError):
    def __init__(self, ref: UUID) -> None:
        super().__init__(f"Training job for {ref} not found")


class InvalidTrainingRequestError(ValidationError):
    default_code = "invalid_training_request"
