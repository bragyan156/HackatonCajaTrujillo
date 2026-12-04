from datetime import date
from decimal import Decimal
from typing import Any

from core.modules.evidence.domain.entities import Evidence
from core.modules.evidence.domain.value_objects import (
    Confidence,
    DocumentType,
    EntryLine,
    EvidenceKind,
    EvidencePath,
    EvidenceStatus,
    ExtractedData,
    Movement,
)
from core.modules.evidence.infrastructure.persistence.sqlalchemy.models import EvidenceModel


def _dec(value: Any) -> Decimal | None:
    return None if value is None else Decimal(str(value))


def _day(value: Any) -> date | None:
    return None if value is None else date.fromisoformat(value)


def _str(value: Decimal | date | None) -> str | None:
    return (
        None if value is None else str(value) if isinstance(value, Decimal) else value.isoformat()
    )


def extraction_to_json(data: ExtractedData) -> dict[str, Any]:
    """Amounts are stored as decimal strings so no precision is lost in JSONB."""
    return {
        "document_type": data.document_type.value,
        "document_date": _str(data.document_date),
        "currency": data.currency,
        "total": _str(data.total),
        "confidence": data.confidence.value,
        "warnings": list(data.warnings),
        "entries": [
            {
                "description": e.description,
                "amount": str(e.amount),
                "movement": e.movement.value,
                "entry_date": _str(e.entry_date),
                "quantity": _str(e.quantity),
                "unit_price": _str(e.unit_price),
            }
            for e in data.entries
        ],
    }


def extraction_from_json(raw: dict[str, Any]) -> ExtractedData:
    return ExtractedData(
        document_type=DocumentType(raw["document_type"]),
        document_date=_day(raw.get("document_date")),
        currency=raw["currency"],
        total=_dec(raw.get("total")),
        confidence=Confidence(raw["confidence"]),
        warnings=tuple(raw.get("warnings", ())),
        entries=tuple(
            EntryLine(
                description=e["description"],
                amount=Decimal(e["amount"]),
                movement=Movement(e["movement"]),
                entry_date=_day(e.get("entry_date")),
                quantity=_dec(e.get("quantity")),
                unit_price=_dec(e.get("unit_price")),
            )
            for e in raw.get("entries", ())
        ),
    )


def to_domain(m: EvidenceModel) -> Evidence:
    return Evidence(
        id=m.id,
        kind=EvidenceKind(m.kind),
        status=EvidenceStatus(m.status),
        client_code=m.client_code,
        description=m.description,
        storage_path=EvidencePath(m.storage_path),
        content_type=m.content_type,
        job_id=m.job_id,
        extraction=extraction_from_json(m.extraction) if m.extraction is not None else None,
        error=m.error,
        created_by=m.created_by,
        reviewed_by=m.reviewed_by,
        confirmed_at=m.confirmed_at,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def write(m: EvidenceModel, e: Evidence) -> None:
    m.id = e.id
    m.kind = e.kind.value
    m.status = e.status.value
    m.client_code = e.client_code
    m.description = e.description
    m.storage_path = e.storage_path.value
    m.content_type = e.content_type
    m.job_id = e.job_id
    m.extraction = extraction_to_json(e.extraction) if e.extraction is not None else None
    m.error = e.error
    m.created_by = e.created_by
    m.reviewed_by = e.reviewed_by
    m.confirmed_at = e.confirmed_at
    m.created_at = e.created_at
    m.updated_at = e.updated_at
