from typing import Protocol
from uuid import UUID

from core.modules.evidence.domain.entities import Evidence
from core.modules.evidence.domain.value_objects import EvidenceKind, ExtractedData


class EvidenceRepositoryPort(Protocol):
    async def add(self, evidence: Evidence) -> Evidence: ...

    async def get(self, evidence_id: UUID) -> Evidence | None: ...

    async def get_by_job_id(self, job_id: UUID) -> Evidence | None: ...

    async def update(self, evidence: Evidence) -> Evidence: ...

    async def path_in_use(self, storage_path: str) -> bool: ...

    async def list(
        self, *, client_code: str | None = None, kind: EvidenceKind | None = None
    ) -> list[Evidence]:
        """Newest first."""
        ...


class ImageDataExtractorPort(Protocol):
    """Reads a document image (receipt, invoice, handwritten notebook) into structured data.

    Raises ``ImageExtractionError`` when the image cannot be read.
    """

    async def extract(self, image: bytes, content_type: str) -> ExtractedData: ...
