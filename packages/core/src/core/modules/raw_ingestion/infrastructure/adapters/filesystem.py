"""Local-disk adapters: the raw store, the manual inbox and the CSV manifest."""

import csv
import hashlib
import shutil
from datetime import date, datetime
from pathlib import Path

from core.modules.raw_ingestion.domain.entities import (
    AcquisitionMethod,
    FetchedFile,
    RawFileRecord,
    RawSourceSpec,
)

HEAD_BYTES = 256 * 1024
_CHUNK = 1024 * 1024

STAGING_DIR = "_staging"
INBOX_DIR = "_inbox"
MANIFEST_FILE = "manifest.csv"
MANIFEST_COLUMNS = (
    "source_key",
    "agency",
    "file_name",
    "url",
    "retrieved_at",
    "size_bytes",
    "sha256",
    "license",
    "method",
    "path",
)


def describe_file(path: Path, url: str) -> FetchedFile:
    """Hash a file on disk in chunks and keep its first bytes."""
    digest = hashlib.sha256()
    head = b""
    size = 0
    with path.open("rb") as fh:
        while chunk := fh.read(_CHUNK):
            if len(head) < HEAD_BYTES:
                head += chunk[: HEAD_BYTES - len(head)]
            digest.update(chunk)
            size += len(chunk)
    return FetchedFile(
        path=str(path), url=url, size_bytes=size, sha256=digest.hexdigest(), head=head
    )


class LocalRawStore:
    """``<root>/<agency>/<YYYY-MM-DD>/<file_name>``; staged downloads go to ``<root>/_staging``."""

    def __init__(self, root: Path) -> None:
        self._root = root

    @property
    def staging_dir(self) -> Path:
        path = self._root / STAGING_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save(self, fetched: FetchedFile, spec: RawSourceSpec, day: date, *, move: bool) -> str:
        folder = self._root / spec.agency / day.isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / spec.file_name
        if target.exists():
            # Same day, different content: keep both, never overwrite a stored raw file.
            target = folder / f"{target.stem}__{fetched.sha256[:8]}{target.suffix}"
        source = Path(fetched.path)
        if move:
            shutil.move(source, target)
        else:
            shutil.copy2(source, target)
        return target.relative_to(self._root).as_posix()

    def discard(self, fetched: FetchedFile) -> None:
        path = Path(fetched.path)
        if path.parent == self._root / STAGING_DIR:
            path.unlink(missing_ok=True)


class LocalInbox:
    """Manual downloads: ``<root>/_inbox/<agency>/<file_name>``."""

    def __init__(self, root: Path) -> None:
        self._root = root / INBOX_DIR

    def path_for(self, spec: RawSourceSpec) -> Path:
        return self._root / spec.agency / spec.file_name

    def find(self, spec: RawSourceSpec) -> FetchedFile | None:
        path = self.path_for(spec)
        if not path.is_file():
            return None
        return describe_file(path, spec.url)


class CsvManifest:
    """``<root>/manifest.csv``: one row per stored file, append-only."""

    def __init__(self, root: Path) -> None:
        self._path = root / MANIFEST_FILE

    @property
    def path(self) -> Path:
        return self._path

    def list(self) -> list[RawFileRecord]:
        if not self._path.is_file():
            return []
        with self._path.open(newline="", encoding="utf-8") as fh:
            return [
                RawFileRecord(
                    source_key=row["source_key"],
                    agency=row["agency"],
                    file_name=row["file_name"],
                    url=row["url"],
                    retrieved_at=datetime.fromisoformat(row["retrieved_at"]),
                    size_bytes=int(row["size_bytes"]),
                    sha256=row["sha256"],
                    license=row["license"],
                    method=AcquisitionMethod(row["method"]),
                    path=row["path"],
                )
                for row in csv.DictReader(fh)
            ]

    def append(self, record: RawFileRecord) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        is_new = not self._path.is_file()
        with self._path.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if is_new:
                writer.writerow(MANIFEST_COLUMNS)
            writer.writerow(
                (
                    record.source_key,
                    record.agency,
                    record.file_name,
                    record.url,
                    record.retrieved_at.isoformat(),
                    record.size_bytes,
                    record.sha256,
                    record.license,
                    record.method.value,
                    record.path,
                )
            )
