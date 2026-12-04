from uuid import UUID

from core.shared.domain.errors import ConflictError, DomainError, NotFoundError


class EvidenceNotFoundError(NotFoundError):
    def __init__(self, ref: UUID) -> None:
        super().__init__(f"Evidence {ref} not found")


class InvalidEvidenceTransitionError(ConflictError):
    default_code = "invalid_evidence_transition"


class ImageExtractionError(DomainError):
    """The image could not be turned into structured data (unreadable, refused, unconfigured)."""

    default_code = "image_extraction_failed"


class EvidencePathInUseError(ConflictError):
    def __init__(self, path: str) -> None:
        super().__init__(f"The image {path} is already registered as evidence")
