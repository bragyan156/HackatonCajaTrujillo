from uuid import UUID

from core.shared.domain.errors import NotFoundError


class ExtractionRunNotFoundError(NotFoundError):
    def __init__(self, ref: UUID) -> None:
        super().__init__(f"Extraction run for {ref} not found")
