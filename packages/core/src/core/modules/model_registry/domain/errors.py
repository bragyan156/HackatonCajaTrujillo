from uuid import UUID

from core.shared.domain.errors import NotFoundError


class ModelNotFoundError(NotFoundError):
    def __init__(self, model_id: UUID) -> None:
        super().__init__(f"Model {model_id} not found")


class ModelVersionNotFoundError(NotFoundError):
    def __init__(self, model_id: UUID, version: int) -> None:
        super().__init__(f"Version {version} of model {model_id} not found")


class NoProductionVersionError(NotFoundError):
    default_code = "no_production_version"

    def __init__(self, model_id: UUID) -> None:
        super().__init__(f"Model {model_id} has no production version")
