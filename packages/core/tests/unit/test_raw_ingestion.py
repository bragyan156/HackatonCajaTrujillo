import csv
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from core.modules.raw_ingestion import (
    DEFAULT_CATALOG,
    AcquisitionMethod,
    CsvManifest,
    FetchedFile,
    FetchKind,
    HttpxRawFetcher,
    LocalInbox,
    LocalRawStore,
    OutcomeStatus,
    RawFileInvalidError,
    RawFormat,
    RawIngestionService,
    RawSourceSpec,
    UnknownRawSourceError,
)
from core.modules.raw_ingestion.domain.validation import validate_fetched
from core.modules.raw_ingestion.infrastructure.adapters.filesystem import describe_file
from core.testing import FixedClock

ICEN = b"% Indice Costero El Nino (ICEN; ENFEN, 2024)\n% yy   mm   ICEN\n" + b"".join(
    f"1950  {m:>2}   -0.{m:02d}\n".encode() for m in range(1, 13)
)
INDECI_HEADER = "CODIGO;FECHA;AÑO;MES;COD. DISTRITO;PELIGRO;TIPO DE PELIGRO\n"
INDECI = (INDECI_HEADER + "1;01/02/2003;2003;2;010101;LLUVIAS;HIDRO\n").encode("cp1252")

ICEN_SPEC = RawSourceSpec(
    key="icen",
    agency="enfen",
    title="ICEN",
    kind=FetchKind.DIRECT,
    url="http://example.test/ICEN.txt",
    file_name="ICEN.txt",
    license="L",
    format=RawFormat.ICEN_TXT,
)
ZIP_SPEC = RawSourceSpec(
    key="zip",
    agency="cenepred",
    title="ZIP",
    kind=FetchKind.DIRECT,
    url="http://example.test/a.zip",
    file_name="a.zip",
    license="L",
)
MANUAL_SPEC = RawSourceSpec(
    key="indeci",
    agency="indeci",
    title="INDECI",
    kind=FetchKind.MANUAL,
    url="http://example.test/BD.csv",
    file_name="BD.csv",
    license="L",
    format=RawFormat.CSV_SEMICOLON,
    expected_columns=("AÑO", "MES", "COD. DISTRITO", "PELIGRO"),
)


class FakeFetcher:
    """Writes canned bytes to the store's staging dir, like the real fetcher."""

    def __init__(self, staging: Path, payloads: dict[str, bytes | Exception]) -> None:
        self._staging = staging
        self.payloads = payloads
        self.calls: list[str] = []

    async def fetch(self, spec: RawSourceSpec) -> FetchedFile:
        self.calls.append(spec.key)
        payload = self.payloads[spec.key]
        if isinstance(payload, Exception):
            raise payload
        path = self._staging / f"{spec.key}.part"
        path.write_bytes(payload)
        return describe_file(path, spec.url)


def build(
    root: Path, payloads: dict[str, bytes | Exception], clock: FixedClock | None = None
) -> tuple[RawIngestionService, FakeFetcher]:
    store = LocalRawStore(root)
    fetcher = FakeFetcher(store.staging_dir, payloads)
    service = RawIngestionService(
        catalog=(ICEN_SPEC, ZIP_SPEC, MANUAL_SPEC),
        fetcher=fetcher,
        inbox=LocalInbox(root),
        store=store,
        manifest=CsvManifest(root),
        clock=clock or FixedClock(datetime(2026, 12, 3, 15, tzinfo=UTC)),
    )
    return service, fetcher


def manifest_rows(root: Path) -> list[dict[str, str]]:
    with (root / "manifest.csv").open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def drop_in_inbox(root: Path, data: bytes = INDECI) -> Path:
    path = root / "_inbox" / "indeci" / "BD.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


async def test_stores_files_unmodified_and_records_them_in_the_manifest(tmp_path: Path) -> None:
    service, _ = build(tmp_path, {"icen": ICEN, "zip": b"PK\x03\x04zipdata"})
    drop_in_inbox(tmp_path)

    outcomes = await service.ingest()

    assert [o.status for o in outcomes] == [OutcomeStatus.STORED] * 3
    assert (tmp_path / "enfen/2026-12-03/ICEN.txt").read_bytes() == ICEN
    assert (tmp_path / "cenepred/2026-12-03/a.zip").read_bytes() == b"PK\x03\x04zipdata"
    assert (tmp_path / "indeci/2026-12-03/BD.csv").read_bytes() == INDECI
    rows = manifest_rows(tmp_path)
    assert [r["source_key"] for r in rows] == ["icen", "zip", "indeci"]
    assert rows[0]["path"] == "enfen/2026-12-03/ICEN.txt"
    assert rows[0]["size_bytes"] == str(len(ICEN))
    assert len(rows[0]["sha256"]) == 64
    assert rows[0]["method"] == "auto" and rows[2]["method"] == "manual"
    assert rows[2]["url"] == "http://example.test/BD.csv"
    assert not list((tmp_path / "_staging").iterdir())
    assert not (tmp_path / "_inbox/indeci/BD.csv").exists()  # moved, not copied


async def test_rerun_with_same_sha256_does_not_duplicate(tmp_path: Path) -> None:
    service, _ = build(tmp_path, {"icen": ICEN, "zip": b"zip"})
    drop_in_inbox(tmp_path)
    await service.ingest()

    again = await service.ingest()

    assert [o.status for o in again] == [OutcomeStatus.UNCHANGED] * 3
    assert len(manifest_rows(tmp_path)) == 3
    assert not list((tmp_path / "_staging").iterdir())


async def test_changed_content_is_stored_as_a_new_dated_version(tmp_path: Path) -> None:
    service, fetcher = build(tmp_path, {"zip": b"v1"})
    await service.ingest(["zip"])
    later = RawIngestionService(
        catalog=service.catalog,
        fetcher=fetcher,
        inbox=LocalInbox(tmp_path),
        store=LocalRawStore(tmp_path),
        manifest=CsvManifest(tmp_path),
        clock=FixedClock(datetime(2027, 1, 15, tzinfo=UTC)),
    )
    fetcher.payloads["zip"] = b"v2"

    [outcome] = await later.ingest(["zip"])

    assert outcome.status is OutcomeStatus.STORED
    assert (tmp_path / "cenepred/2026-12-03/a.zip").read_bytes() == b"v1"
    assert (tmp_path / "cenepred/2027-01-15/a.zip").read_bytes() == b"v2"
    assert [r["path"] for r in manifest_rows(tmp_path)] == [
        "cenepred/2026-12-03/a.zip",
        "cenepred/2027-01-15/a.zip",
    ]


async def test_same_day_change_keeps_both_files(tmp_path: Path) -> None:
    service, fetcher = build(tmp_path, {"zip": b"v1"})
    await service.ingest(["zip"])
    fetcher.payloads["zip"] = b"v2"

    [outcome] = await service.ingest(["zip"])

    assert outcome.status is OutcomeStatus.STORED and outcome.record is not None
    assert outcome.record.path.startswith("cenepred/2026-12-03/a__")
    assert (tmp_path / "cenepred/2026-12-03/a.zip").read_bytes() == b"v1"


async def test_a_failing_source_is_reported_and_the_rest_continue(tmp_path: Path) -> None:
    service, _ = build(tmp_path, {"icen": RuntimeError("timeout"), "zip": b"zip"})
    seen: list[str] = []

    outcomes = await service.ingest(on_outcome=lambda o: seen.append(o.source_key))

    by_key = {o.source_key: o for o in outcomes}
    assert by_key["icen"].status is OutcomeStatus.FAILED
    assert "timeout" in by_key["icen"].message
    assert by_key["zip"].status is OutcomeStatus.STORED
    assert seen == ["icen", "zip", "indeci"]
    assert [r["source_key"] for r in manifest_rows(tmp_path)] == ["zip"]


async def test_invalid_file_is_rejected_and_not_stored(tmp_path: Path) -> None:
    service, _ = build(tmp_path, {"icen": b"<html>blocked</html>", "zip": b""})

    outcomes = await service.ingest(["icen", "zip"])

    assert [o.status for o in outcomes] == [OutcomeStatus.FAILED] * 2
    assert "empty" in outcomes[1].message
    assert not (tmp_path / "manifest.csv").exists()
    assert not (tmp_path / "enfen").exists()
    assert not list((tmp_path / "_staging").iterdir())


async def test_manual_source_missing_from_inbox_is_reported_with_instructions(
    tmp_path: Path,
) -> None:
    service, fetcher = build(tmp_path, {})

    [outcome] = await service.ingest(["indeci"])

    assert outcome.status is OutcomeStatus.MISSING
    assert "http://example.test/BD.csv" in outcome.message
    assert "_inbox/indeci/BD.csv" in outcome.message
    assert fetcher.calls == []


async def test_manual_source_already_stored_stays_unchanged_when_inbox_is_empty(
    tmp_path: Path,
) -> None:
    service, _ = build(tmp_path, {})
    drop_in_inbox(tmp_path)
    await service.ingest(["indeci"])

    [outcome] = await service.ingest(["indeci"])

    assert outcome.status is OutcomeStatus.UNCHANGED
    assert "indeci/2026-12-03/BD.csv" in outcome.message


async def test_invalid_manual_file_stays_in_the_inbox(tmp_path: Path) -> None:
    service, _ = build(tmp_path, {})
    inbox_file = drop_in_inbox(tmp_path, b"A;B\n1;2\n")

    [outcome] = await service.ingest(["indeci"])

    assert outcome.status is OutcomeStatus.FAILED and "missing columns" in outcome.message
    assert inbox_file.exists()


async def test_unknown_source_keys_are_rejected(tmp_path: Path) -> None:
    service, _ = build(tmp_path, {})
    with pytest.raises(UnknownRawSourceError):
        await service.ingest(["nope"])


def test_csv_validation_reads_latin1_headers() -> None:
    fetched = FetchedFile(path="x", url="u", size_bytes=len(INDECI), sha256="0" * 64, head=INDECI)
    validate_fetched(MANUAL_SPEC, fetched)


def test_icen_validation_rejects_non_numeric_rows() -> None:
    bad = ICEN + b"1951 1 n/a\n"
    fetched = FetchedFile(path="x", url="u", size_bytes=len(bad), sha256="0" * 64, head=bad)
    with pytest.raises(RawFileInvalidError):
        validate_fetched(ICEN_SPEC, fetched)


def test_default_catalog_keys_are_unique_and_indeci_is_manual() -> None:
    keys = [spec.key for spec in DEFAULT_CATALOG]
    assert len(keys) == len(set(keys))
    indeci = [s for s in DEFAULT_CATALOG if s.agency == "indeci"]
    assert indeci and all(s.method is AcquisitionMethod.MANUAL for s in indeci)


# --- HTTP fetcher ---------------------------------------------------------------------


def read(path: str | Path) -> bytes:
    return Path(path).read_bytes()


def entries(path: Path) -> list[Path]:
    return list(path.iterdir())


def fetcher_with(tmp_path: Path, handler: httpx.MockTransport) -> HttpxRawFetcher:
    return HttpxRawFetcher(tmp_path, transport=handler, backoff_seconds=0)


async def test_http_fetcher_resolves_figshare_and_downloads(tmp_path: Path) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.example.test":
            return httpx.Response(
                200,
                json={
                    "files": [
                        {"name": "other.nc", "download_url": "http://dl.example.test/1"},
                        {"name": "PISCOp_m.nc", "download_url": "http://dl.example.test/2"},
                    ]
                },
            )
        assert str(request.url) == "http://dl.example.test/2"
        return httpx.Response(200, content=b"netcdf-bytes")

    spec = RawSourceSpec(
        key="p",
        agency="senamhi",
        title="P",
        kind=FetchKind.FIGSHARE,
        url="http://api.example.test/articles/1",
        file_name="PISCOp_m.nc",
        license="L",
    )
    fetched = await fetcher_with(tmp_path, httpx.MockTransport(handle)).fetch(spec)

    assert fetched.url == "http://dl.example.test/2"
    assert read(fetched.path) == b"netcdf-bytes"
    assert fetched.size_bytes == 12 and fetched.head == b"netcdf-bytes"


async def test_http_fetcher_resolves_hdx_resource(tmp_path: Path) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        if "package_show" in request.url.path:
            resources = [{"name": "b.shp.zip", "url": "http://dl.example.test/b"}]
            return httpx.Response(200, json={"result": {"resources": resources}})
        return httpx.Response(200, content=b"PK")

    spec = RawSourceSpec(
        key="h",
        agency="hdx",
        title="H",
        kind=FetchKind.HDX,
        url="http://api.example.test/package_show?id=x",
        file_name="b.shp.zip",
        license="L",
    )
    fetched = await fetcher_with(tmp_path, httpx.MockTransport(handle)).fetch(spec)
    assert fetched.url == "http://dl.example.test/b"


async def test_http_fetcher_fails_fast_on_4xx_and_leaves_no_partial_file(tmp_path: Path) -> None:
    calls = 0

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(418, content=b"<html>blocked</html>")

    with pytest.raises(Exception, match="HTTP 418"):
        await fetcher_with(tmp_path, httpx.MockTransport(handle)).fetch(ZIP_SPEC)
    assert calls == 1
    assert entries(tmp_path) == []


async def test_http_fetcher_retries_server_errors(tmp_path: Path) -> None:
    responses = [httpx.Response(503), httpx.Response(200, content=b"ok")]

    def handle(request: httpx.Request) -> httpx.Response:
        return responses.pop(0)

    fetched = await fetcher_with(tmp_path, httpx.MockTransport(handle)).fetch(ZIP_SPEC)
    assert read(fetched.path) == b"ok"


async def test_http_fetcher_rejects_a_truncated_body(tmp_path: Path) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-length": "10"}, content=b"abc")

    fetcher = HttpxRawFetcher(
        tmp_path, transport=httpx.MockTransport(handle), attempts=2, backoff_seconds=0
    )
    with pytest.raises(Exception, match="incompleta"):
        await fetcher.fetch(ZIP_SPEC)
    assert entries(tmp_path) == []
