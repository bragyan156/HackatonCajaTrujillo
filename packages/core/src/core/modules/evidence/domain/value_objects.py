import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from core.shared.domain.errors import ValidationError

MAX_IMAGE_BYTES = 10 * 1024 * 1024
"""Largest image the module accepts (10 MB)."""

IMAGE_CONTENT_TYPES: dict[str, str] = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}

_UPLOAD_PATH = re.compile(r"evidence/uploads/[0-9a-f-]{36}\.(jpg|jpeg|png|webp)")
_CURRENCY = re.compile(r"^[A-Z]{3}$")


class EvidenceKind(StrEnum):
    """The two upload options: a photo kept as-is, or a document whose data is extracted."""

    PHOTO = "photo"
    DOCUMENT = "document"


class EvidenceStatus(StrEnum):
    """Photo: ``stored``. Document: queued -> extracting -> needs_review | failed -> confirmed."""

    STORED = "stored"
    QUEUED = "queued"
    EXTRACTING = "extracting"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"
    CONFIRMED = "confirmed"


class DocumentType(StrEnum):
    RECEIPT = "receipt"
    INVOICE = "invoice"
    SALES_NOTEBOOK = "sales_notebook"
    OTHER = "other"


class Movement(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True, slots=True)
class ImageFile:
    """An accepted image name: its extension decides the content type."""

    extension: str
    content_type: str

    @classmethod
    def from_filename(cls, filename: str) -> "ImageFile":
        _, dot, extension = filename.strip().lower().rpartition(".")
        content_type = IMAGE_CONTENT_TYPES.get(extension) if dot else None
        if content_type is None:
            raise ValidationError("Only .jpg, .jpeg, .png and .webp images can be uploaded")
        return cls(extension=extension, content_type=content_type)


@dataclass(frozen=True, slots=True)
class EvidencePath:
    """Where an uploaded evidence image lives in the bucket: ``evidence/uploads/{id}.{ext}``."""

    value: str

    def __post_init__(self) -> None:
        if _UPLOAD_PATH.fullmatch(self.value) is None:
            raise ValidationError("storage_path must be an uploaded evidence image")

    @classmethod
    def upload(cls, upload_id: UUID, image: ImageFile) -> "EvidencePath":
        return cls(f"evidence/uploads/{upload_id}.{image.extension}")

    @property
    def image(self) -> ImageFile:
        return ImageFile.from_filename(self.value)


def client_code(value: str) -> str:
    """The client reference an advisor types (1-64 characters, trimmed)."""
    code = value.strip()
    if not 1 <= len(code) <= 64:
        raise ValidationError("client_code must have between 1 and 64 characters")
    return code


@dataclass(frozen=True, slots=True)
class EntryLine:
    """One line read from a document: a sale, a purchase, an expense."""

    description: str
    amount: Decimal
    movement: Movement
    entry_date: date | None = None
    quantity: Decimal | None = None
    unit_price: Decimal | None = None

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValidationError("An entry amount cannot be negative")
        if self.quantity is not None and self.quantity < 0:
            raise ValidationError("An entry quantity cannot be negative")
        if self.unit_price is not None and self.unit_price < 0:
            raise ValidationError("An entry unit price cannot be negative")


@dataclass(frozen=True, slots=True)
class ExtractedData:
    """The structured content of a document image, extracted or corrected by an advisor."""

    document_type: DocumentType
    currency: str
    entries: tuple[EntryLine, ...]
    confidence: Confidence
    document_date: date | None = None
    total: Decimal | None = None
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if _CURRENCY.match(self.currency) is None:
            raise ValidationError("currency must be a three-letter ISO code such as PEN")
        if self.total is not None and self.total < 0:
            raise ValidationError("A document total cannot be negative")

    def total_for(self, movement: Movement) -> Decimal:
        return sum((e.amount for e in self.entries if e.movement is movement), Decimal(0))
