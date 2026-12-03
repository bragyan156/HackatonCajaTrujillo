"""Training module: dataset version + algorithm -> model version.

Public API only; ORM models are never exported.
"""

from core.modules.training.application.ports import (
    ModelTrainerPort,
    TrainedModel,
    TrainingJobRepositoryPort,
)
from core.modules.training.application.services import (
    TrainingService,
)
from core.modules.training.domain.entities import (
    Algorithm,
    TrainingJob,
)
from core.modules.training.domain.errors import (
    InvalidTrainingRequestError,
    TrainingJobNotFoundError,
)
from core.modules.training.infrastructure.adapters import (
    SklearnModelTrainer,
)
from core.modules.training.infrastructure.persistence.sqlalchemy import (
    SqlAlchemyTrainingJobRepository,
)

__all__ = [
    "Algorithm",
    "InvalidTrainingRequestError",
    "ModelTrainerPort",
    "SklearnModelTrainer",
    "SqlAlchemyTrainingJobRepository",
    "TrainedModel",
    "TrainingJob",
    "TrainingJobNotFoundError",
    "TrainingJobRepositoryPort",
    "TrainingService",
]
