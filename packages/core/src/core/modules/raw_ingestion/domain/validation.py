"""Checks on a raw file's first bytes. Pure: no I/O, the caller passes the bytes."""

import re

from core.modules.raw_ingestion.domain.entities import FetchedFile, RawFormat, RawSourceSpec
from core.modules.raw_ingestion.domain.errors import RawFileInvalidError

ICEN_MIN_ROWS = 12
_ICEN_ROW = re.compile(r"^\s*(\d{4})\s+(\d{1,2})\s+(-?\d+(?:\.\d+)?)\s*$")


def decode_text(data: bytes) -> str:
    """UTF-8 first (BOM stripped); public Peruvian files are often Latin-1 / Windows-1252."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def normalize_column(name: str) -> str:
    return " ".join(name.strip().strip('"').upper().split())


def csv_header(head: bytes, delimiter: str = ";") -> list[str]:
    first_line = decode_text(head).splitlines()[0] if head else ""
    return [normalize_column(col) for col in first_line.split(delimiter)]


def validate_fetched(spec: RawSourceSpec, fetched: FetchedFile) -> None:
    """Raise ``RawFileInvalidError`` when the file is empty or not shaped as expected."""
    if fetched.size_bytes <= 0 or not fetched.head:
        raise RawFileInvalidError(f"{spec.key}: file is empty")
    if spec.format is RawFormat.CSV_SEMICOLON:
        _validate_csv(spec, fetched.head)
    elif spec.format is RawFormat.ICEN_TXT:
        _validate_icen(spec, fetched)


def _validate_csv(spec: RawSourceSpec, head: bytes) -> None:
    header = csv_header(head)
    if len(header) < 2:
        raise RawFileInvalidError(f"{spec.key}: header is not ';'-separated")
    missing = [c for c in spec.expected_columns if normalize_column(c) not in header]
    if missing:
        raise RawFileInvalidError(f"{spec.key}: missing columns {missing}")


def _validate_icen(spec: RawSourceSpec, fetched: FetchedFile) -> None:
    lines = decode_text(fetched.head).splitlines()
    if fetched.size_bytes > len(fetched.head) and lines:
        lines = lines[:-1]  # the head may cut the last line
    comments = [line for line in lines if line.lstrip().startswith("%")]
    rows = [line for line in lines if line.strip() and not line.lstrip().startswith("%")]
    if not any("ICEN" in c.upper() for c in comments):
        raise RawFileInvalidError(f"{spec.key}: no '% ... ICEN' header comment")
    bad = [row for row in rows if not _ICEN_ROW.match(row)]
    if bad:
        raise RawFileInvalidError(f"{spec.key}: rows not 'year month value', e.g. {bad[0]!r}")
    if len(rows) < ICEN_MIN_ROWS:
        raise RawFileInvalidError(f"{spec.key}: only {len(rows)} data rows")
