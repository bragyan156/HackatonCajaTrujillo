from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from core.modules.evidence import (
    Confidence,
    DocumentType,
    EntryLine,
    Evidence,
    EvidenceSummary,
    ExtractedData,
    Movement,
)
from core.shared.application.ports import SignedUpload

EvidenceKindName = Literal["photo", "document"]
EvidenceStatusName = Literal[
    "stored", "queued", "extracting", "needs_review", "failed", "confirmed"
]
DocumentTypeName = Literal["receipt", "invoice", "sales_notebook", "other"]
MovementName = Literal["income", "expense"]
ConfidenceName = Literal["high", "medium", "low"]


class EvidenceUploadUrlIn(BaseModel):
    filename: str = Field(min_length=1, max_length=255)


class EvidenceCreateIn(BaseModel):
    storage_path: str = Field(min_length=1, max_length=1024)
    client_code: str = Field(min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=1000)


class EntryLineIn(BaseModel):
    description: str = Field(max_length=500)
    amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    movement: MovementName
    entry_date: date | None = None
    quantity: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=4)
    unit_price: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)


class ExtractedDataIn(BaseModel):
    """The advisor's reviewed version of a document's data."""

    document_type: DocumentTypeName
    document_date: date | None = None
    currency: str = Field(default="PEN", pattern=r"^[A-Z]{3}$")
    total: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    confidence: ConfidenceName = "high"
    warnings: list[str] = Field(default_factory=list, max_length=50)
    entries: list[EntryLineIn] = Field(max_length=500)

    def to_domain(self) -> ExtractedData:
        return ExtractedData(
            document_type=DocumentType(self.document_type),
            document_date=self.document_date,
            currency=self.currency,
            total=self.total,
            confidence=Confidence(self.confidence),
            warnings=tuple(self.warnings),
            entries=tuple(
                EntryLine(
                    description=e.description.strip(),
                    amount=e.amount,
                    movement=Movement(e.movement),
                    entry_date=e.entry_date,
                    quantity=e.quantity,
                    unit_price=e.unit_price,
                )
                for e in self.entries
            ),
        )


def _num(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


class EntryLineOut(BaseModel):
    description: str
    amount: float
    movement: MovementName
    entry_date: date | None
    quantity: float | None
    unit_price: float | None

    @classmethod
    def from_domain(cls, e: EntryLine) -> "EntryLineOut":
        return cls(
            description=e.description,
            amount=float(e.amount),
            movement=e.movement.value,
            entry_date=e.entry_date,
            quantity=_num(e.quantity),
            unit_price=_num(e.unit_price),
        )


class ExtractedDataOut(BaseModel):
    document_type: DocumentTypeName
    document_date: date | None
    currency: str
    total: float | None
    confidence: ConfidenceName
    warnings: list[str]
    entries: list[EntryLineOut]
    income_total: float
    expense_total: float

    @classmethod
    def from_domain(cls, d: ExtractedData) -> "ExtractedDataOut":
        return cls(
            document_type=d.document_type.value,
            document_date=d.document_date,
            currency=d.currency,
            total=_num(d.total),
            confidence=d.confidence.value,
            warnings=list(d.warnings),
            entries=[EntryLineOut.from_domain(e) for e in d.entries],
            income_total=float(d.total_for(Movement.INCOME)),
            expense_total=float(d.total_for(Movement.EXPENSE)),
        )


class EvidenceOut(BaseModel):
    id: UUID
    kind: EvidenceKindName
    status: EvidenceStatusName
    client_code: str
    description: str | None
    content_type: str
    job_id: UUID | None
    extraction: ExtractedDataOut | None
    error: str | None
    created_by: UUID | None
    reviewed_by: UUID | None
    confirmed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, e: Evidence) -> "EvidenceOut":
        return cls(
            id=e.id,
            kind=e.kind.value,
            status=e.status.value,
            client_code=e.client_code,
            description=e.description,
            content_type=e.content_type,
            job_id=e.job_id,
            extraction=ExtractedDataOut.from_domain(e.extraction) if e.extraction else None,
            error=e.error,
            created_by=e.created_by,
            reviewed_by=e.reviewed_by,
            confirmed_at=e.confirmed_at,
            created_at=e.created_at,
            updated_at=e.updated_at,
        )


class EvidenceImageUrlOut(BaseModel):
    url: str
    expires_in: int


class DailyAmountsOut(BaseModel):
    day: date
    income: float
    expense: float


class DocumentTypeAmountsOut(BaseModel):
    document_type: DocumentTypeName
    document_count: int
    income: float
    expense: float


class EvidenceSummaryOut(BaseModel):
    confirmed_documents: int
    pending_review: int
    photos: int
    income_total: float
    expense_total: float
    net: float
    currencies: list[str]
    by_date: list[DailyAmountsOut]
    by_document_type: list[DocumentTypeAmountsOut]

    @classmethod
    def from_domain(cls, s: EvidenceSummary) -> "EvidenceSummaryOut":
        return cls(
            confirmed_documents=s.confirmed_documents,
            pending_review=s.pending_review,
            photos=s.photos,
            income_total=float(s.income_total),
            expense_total=float(s.expense_total),
            net=float(s.net),
            currencies=list(s.currencies),
            by_date=[
                DailyAmountsOut(day=d.day, income=float(d.income), expense=float(d.expense))
                for d in s.by_date
            ],
            by_document_type=[
                DocumentTypeAmountsOut(
                    document_type=t.document_type.value,
                    document_count=t.document_count,
                    income=float(t.income),
                    expense=float(t.expense),
                )
                for t in s.by_document_type
            ],
        )


class UploadUrlOut(BaseModel):
    path: str
    signed_url: str
    token: str

    @classmethod
    def from_domain(cls, upload: SignedUpload) -> "UploadUrlOut":
        return cls(path=upload.path, signed_url=upload.signed_url, token=upload.token)
