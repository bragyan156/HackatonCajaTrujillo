from uuid import UUID

from core.shared.domain.errors import ConflictError, NotFoundError, ValidationError


class DatasetNotFoundError(NotFoundError):
    def __init__(self, dataset_id: UUID) -> None:
        super().__init__(f"Dataset {dataset_id} not found")


class DatasetVersionNotFoundError(NotFoundError):
    def __init__(self, version_id: UUID) -> None:
        super().__init__(f"Dataset version {version_id} not found")


class DuplicateDatasetError(ConflictError):
    def __init__(self, name: str) -> None:
        super().__init__(f"A dataset named {name!r} already exists")


class InvalidTabularFileError(ValidationError):
    default_code = "invalid_file"
