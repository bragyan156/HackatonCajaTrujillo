from uuid import UUID

from core.shared.domain.errors import NotFoundError, ValidationError


class PredictionBatchNotFoundError(NotFoundError):
    def __init__(self, ref: UUID) -> None:
        super().__init__(f"Prediction batch for {ref} not found")


class InvalidPredictionInputError(ValidationError):
    default_code = "invalid_prediction_input"
