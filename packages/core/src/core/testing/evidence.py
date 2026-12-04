"""In-memory fakes for the evidence module. Test support only."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from core.modules.evidence.domain.entities import Evidence
from core.modules.evidence.domain.errors import ImageExtractionError
from core.modules.evidence.domain.value_objects import (
    Confidence,
    DocumentType,
    EntryLine,
    EvidenceKind,
    ExtractedData,
    Movement,
)

SAMPLE_EXTRACTION = ExtractedData(
    document_type=DocumentType.SALES_NOTEBOOK,
    document_date=date(2026, 1, 5),
    currency="PEN",
    total=Decimal("150.50"),
    confidence=Confidence.MEDIUM,
    warnings=("Una línea no se pudo leer",),
    entries=(
        EntryLine("Venta de pan", Decimal("120.50"), Movement.INCOME, date(2026, 1, 5)),
        EntryLine("Venta de leche", Decimal("30.00"), Movement.INCOME),
        EntryLine("Compra de harina", Decimal("45.00"), Movement.EXPENSE, date(2026, 1, 6)),
    ),
)


class InMemoryEvidenceRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, Evidence] = {}

    async def add(self, evidence: Evidence) -> Evidence:
        self.items[evidence.id] = evidence
        return evidence

    async def get(self, evidence_id: UUID) -> Evidence | None:
        return self.items.get(evidence_id)

    async def get_by_job_id(self, job_id: UUID) -> Evidence | None:
        return next((e for e in self.items.values() if e.job_id == job_id), None)

    async def update(self, evidence: Evidence) -> Evidence:
        if evidence.id not in self.items:
            raise LookupError(f"Evidence {evidence.id} not found")
        self.items[evidence.id] = evidence
        return evidence

    async def path_in_use(self, storage_path: str) -> bool:
        return any(e.storage_path.value == storage_path for e in self.items.values())

    async def list(
        self, *, client_code: str | None = None, kind: EvidenceKind | None = None
    ) -> list[Evidence]:
        ordered = sorted(self.items.values(), key=lambda e: e.created_at, reverse=True)
        return [
            e
            for e in ordered
            if (client_code is None or e.client_code == client_code)
            and (kind is None or e.kind is kind)
        ]


class FakeImageDataExtractor:
    """Returns ``result`` (or raises ``error``) and records what it was asked to read."""

    def __init__(self, result: ExtractedData = SAMPLE_EXTRACTION, error: str | None = None) -> None:
        self.result = result
        self.error = error
        self.calls: list[tuple[bytes, str]] = []

    async def extract(self, image: bytes, content_type: str) -> ExtractedData:
        self.calls.append((image, content_type))
        if self.error is not None:
            raise ImageExtractionError(self.error)
        return self.result
