"""Evidence module: photos kept as visual evidence, and document images (receipts, invoices,
handwritten notebooks) whose data is extracted, reviewed and summarized.

Public API only; ORM models are never exported.
"""

from core.modules.evidence.application.ports import (
    EvidenceRepositoryPort,
    ImageDataExtractorPort,
)
from core.modules.evidence.application.services import EvidenceService
from core.modules.evidence.domain.entities import Evidence
from core.modules.evidence.domain.errors import (
    EvidenceNotFoundError,
    EvidencePathInUseError,
    ImageExtractionError,
    InvalidEvidenceTransitionError,
)
from core.modules.evidence.domain.services import (
    DailyAmounts,
    DocumentTypeAmounts,
    EvidenceSummary,
    summarize,
)
from core.modules.evidence.domain.value_objects import (
    MAX_IMAGE_BYTES,
    Confidence,
    DocumentType,
    EntryLine,
    EvidenceKind,
    EvidencePath,
    EvidenceStatus,
    ExtractedData,
    ImageFile,
    Movement,
)
from core.modules.evidence.infrastructure.adapters import (
    ClaudeImageDataExtractor,
    OpenAICompatibleImageDataExtractor,
    UnconfiguredImageDataExtractor,
)
from core.modules.evidence.infrastructure.persistence.sqlalchemy import (
    SqlAlchemyEvidenceRepository,
)

__all__ = [
    "MAX_IMAGE_BYTES",
    "ClaudeImageDataExtractor",
    "Confidence",
    "DailyAmounts",
    "DocumentType",
    "DocumentTypeAmounts",
    "EntryLine",
    "Evidence",
    "EvidenceKind",
    "EvidenceNotFoundError",
    "EvidencePath",
    "EvidencePathInUseError",
    "EvidenceRepositoryPort",
    "EvidenceService",
    "EvidenceStatus",
    "EvidenceSummary",
    "ExtractedData",
    "ImageDataExtractorPort",
    "ImageExtractionError",
    "ImageFile",
    "InvalidEvidenceTransitionError",
    "Movement",
    "OpenAICompatibleImageDataExtractor",
    "SqlAlchemyEvidenceRepository",
    "UnconfiguredImageDataExtractor",
    "summarize",
]
