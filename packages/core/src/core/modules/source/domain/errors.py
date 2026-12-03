from uuid import UUID

from core.shared.domain.errors import ConflictError, DomainError, NotFoundError


class SourceNotFoundError(NotFoundError):
    def __init__(self, source_id: UUID) -> None:
        super().__init__(f"Source {source_id} not found")


class DuplicateSourceError(ConflictError):
    def __init__(self, name: str) -> None:
        super().__init__(f"A source named {name!r} already exists")


class ConnectorNotImplementedError(DomainError):
    default_code = "connector_not_implemented"
