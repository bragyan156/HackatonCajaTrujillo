"""The manager's view of the evidence: totals computed from confirmed documents only."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from core.modules.evidence.domain.entities import Evidence
from core.modules.evidence.domain.value_objects import (
    DocumentType,
    EvidenceKind,
    EvidenceStatus,
    Movement,
)

_ZERO = Decimal(0)


@dataclass(frozen=True, slots=True)
class DailyAmounts:
    day: date
    income: Decimal
    expense: Decimal


@dataclass(frozen=True, slots=True)
class DocumentTypeAmounts:
    document_type: DocumentType
    document_count: int
    income: Decimal
    expense: Decimal


@dataclass(frozen=True, slots=True)
class EvidenceSummary:
    confirmed_documents: int
    pending_review: int
    photos: int
    income_total: Decimal
    expense_total: Decimal
    currencies: tuple[str, ...]
    by_date: tuple[DailyAmounts, ...]
    by_document_type: tuple[DocumentTypeAmounts, ...]

    @property
    def net(self) -> Decimal:
        return self.income_total - self.expense_total


def summarize(evidence: Iterable[Evidence]) -> EvidenceSummary:
    """Aggregate confirmed documents. Entries without a date (on the line or the document)
    count in the totals but not in ``by_date``."""
    items = list(evidence)
    confirmed = [
        e
        for e in items
        if e.kind is EvidenceKind.DOCUMENT
        and e.status is EvidenceStatus.CONFIRMED
        and e.extraction is not None
    ]
    daily: dict[date, list[Decimal]] = defaultdict(lambda: [_ZERO, _ZERO])
    per_type: dict[DocumentType, list[Decimal]] = defaultdict(lambda: [_ZERO, _ZERO, _ZERO])
    income = expense = _ZERO
    currencies: set[str] = set()
    for item in confirmed:
        data = item.extraction
        assert data is not None
        currencies.add(data.currency)
        bucket = per_type[data.document_type]
        bucket[0] += 1
        for entry in data.entries:
            slot = 0 if entry.movement is Movement.INCOME else 1
            if slot == 0:
                income += entry.amount
            else:
                expense += entry.amount
            bucket[slot + 1] += entry.amount
            day = entry.entry_date or data.document_date
            if day is not None:
                daily[day][slot] += entry.amount
    return EvidenceSummary(
        confirmed_documents=len(confirmed),
        pending_review=sum(
            1
            for e in items
            if e.kind is EvidenceKind.DOCUMENT and e.status is EvidenceStatus.NEEDS_REVIEW
        ),
        photos=sum(1 for e in items if e.kind is EvidenceKind.PHOTO),
        income_total=income,
        expense_total=expense,
        currencies=tuple(sorted(currencies)),
        by_date=tuple(DailyAmounts(d, v[0], v[1]) for d, v in sorted(daily.items())),
        by_document_type=tuple(
            DocumentTypeAmounts(t, int(v[0]), v[1], v[2])
            for t, v in sorted(per_type.items(), key=lambda kv: kv[0].value)
        ),
    )
