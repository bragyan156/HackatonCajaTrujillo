from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

import pytest

from core.modules.evidence import (
    Confidence,
    DocumentType,
    EntryLine,
    Evidence,
    EvidencePath,
    EvidenceStatus,
    ExtractedData,
    ImageFile,
    InvalidEvidenceTransitionError,
    Movement,
    summarize,
)
from core.modules.evidence.domain.value_objects import client_code
from core.shared.domain.errors import ValidationError
from core.testing import SAMPLE_EXTRACTION

NOW = datetime(2026, 1, 1, tzinfo=UTC)
USER = UUID(int=7)


def path(n: int = 1, ext: str = "jpg") -> EvidencePath:
    return EvidencePath.upload(UUID(int=n), ImageFile.from_filename(f"x.{ext}"))


def photo(n: int = 1, client: str = "C-1") -> Evidence:
    return Evidence.photo(
        evidence_id=UUID(int=n), client_code=client, description=" ", storage_path=path(n),
        created_by=USER, now=NOW,
    )  # fmt: skip


def document(n: int = 1, client: str = "C-1") -> Evidence:
    return Evidence.document(
        evidence_id=UUID(int=n), client_code=client, description="Cuaderno",
        storage_path=path(n, "png"), job_id=UUID(int=100 + n), created_by=USER, now=NOW,
    )  # fmt: skip


def confirmed(n: int, data: ExtractedData, client: str = "C-1") -> Evidence:
    doc = document(n, client).start_extraction(NOW).extracted(data, NOW)
    return doc.confirm(USER, NOW)


@pytest.mark.parametrize(
    ("name", "content_type"),
    [
        ("a.JPG", "image/jpeg"),
        ("b.jpeg", "image/jpeg"),
        ("c.png", "image/png"),
        ("d.webp", "image/webp"),
    ],
)
def test_image_file_accepts_jpeg_png_webp(name: str, content_type: str) -> None:
    assert ImageFile.from_filename(name).content_type == content_type


@pytest.mark.parametrize("name", ["a.pdf", "a.heic", "jpg", "", "a.jpg.exe"])
def test_image_file_rejects_other_files(name: str) -> None:
    with pytest.raises(ValidationError):
        ImageFile.from_filename(name)


def test_evidence_path_is_canonical() -> None:
    assert path(1).value == f"evidence/uploads/{UUID(int=1)}.jpg"
    with pytest.raises(ValidationError):
        EvidencePath("raw/x/uploads/a.csv")
    with pytest.raises(ValidationError):
        EvidencePath(f"evidence/uploads/../{UUID(int=1)}.jpg")


def test_client_code_is_trimmed_and_bounded() -> None:
    assert client_code("  C-1 ") == "C-1"
    for bad in ("", "   ", "x" * 65):
        with pytest.raises(ValidationError):
            client_code(bad)


def test_values_reject_negative_amounts_and_bad_currency() -> None:
    with pytest.raises(ValidationError):
        EntryLine("x", Decimal("-1"), Movement.INCOME)
    with pytest.raises(ValidationError):
        replace(SAMPLE_EXTRACTION, currency="soles")


def test_photo_is_stored_and_never_extracted() -> None:
    item = photo()
    assert item.status is EvidenceStatus.STORED and item.description is None
    assert item.content_type == "image/jpeg" and item.job_id is None
    with pytest.raises(InvalidEvidenceTransitionError):
        item.start_extraction(NOW)
    with pytest.raises(InvalidEvidenceTransitionError):
        item.confirm(USER, NOW)


def test_document_lifecycle_extract_review_confirm() -> None:
    doc = document()
    assert doc.status is EvidenceStatus.QUEUED and doc.content_type == "image/png"
    extracting = doc.start_extraction(NOW)
    reviewed = extracting.extracted(SAMPLE_EXTRACTION, NOW)
    assert (
        reviewed.status is EvidenceStatus.NEEDS_REVIEW and reviewed.extraction == SAMPLE_EXTRACTION
    )
    done = reviewed.confirm(USER, NOW)
    assert done.status is EvidenceStatus.CONFIRMED and done.reviewed_by == USER
    assert done.confirmed_at == NOW
    with pytest.raises(InvalidEvidenceTransitionError):
        done.correct(SAMPLE_EXTRACTION, USER, NOW)
    with pytest.raises(InvalidEvidenceTransitionError):
        doc.confirm(USER, NOW)


def test_a_failed_document_can_be_typed_in_by_hand() -> None:
    failed = document().start_extraction(NOW).fail("unreadable", NOW)
    assert failed.status is EvidenceStatus.FAILED and failed.error == "unreadable"
    corrected = failed.correct(SAMPLE_EXTRACTION, USER, NOW)
    assert corrected.status is EvidenceStatus.NEEDS_REVIEW and corrected.reviewed_by == USER


def test_summary_counts_confirmed_documents_only() -> None:
    other = ExtractedData(
        document_type=DocumentType.RECEIPT,
        currency="PEN",
        confidence=Confidence.HIGH,
        document_date=date(2026, 1, 5),
        entries=(EntryLine("Venta", Decimal("10"), Movement.INCOME),),
    )
    pending = document(5).start_extraction(NOW).extracted(other, NOW)
    summary = summarize(
        [photo(1), confirmed(2, SAMPLE_EXTRACTION), confirmed(3, other), pending, document(4)]
    )
    assert summary.confirmed_documents == 2
    assert summary.pending_review == 1 and summary.photos == 1
    assert summary.income_total == Decimal("160.50")
    assert summary.expense_total == Decimal("45.00")
    assert summary.net == Decimal("115.50")
    assert summary.currencies == ("PEN",)
    # Lines without their own date fall back to the document date.
    assert [(d.day, d.income, d.expense) for d in summary.by_date] == [
        (date(2026, 1, 5), Decimal("160.50"), Decimal(0)),
        (date(2026, 1, 6), Decimal(0), Decimal("45.00")),
    ]
    assert [(t.document_type, t.document_count, t.income) for t in summary.by_document_type] == [
        (DocumentType.RECEIPT, 1, Decimal("10")),
        (DocumentType.SALES_NOTEBOOK, 1, Decimal("150.50")),
    ]


def test_undated_lines_count_in_totals_but_not_per_day() -> None:
    undated = replace(SAMPLE_EXTRACTION, document_date=None)
    summary = summarize([confirmed(1, undated)])
    assert summary.income_total == Decimal("150.50")
    assert [d.day for d in summary.by_date] == [date(2026, 1, 5), date(2026, 1, 6)]
