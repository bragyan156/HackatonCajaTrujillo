"""Download the raw public sources to local disk.

    pnpm raw:ingest                       # every source
    pnpm raw:ingest -- --only enfen_icen  # some sources
    pnpm raw:ingest -- --list             # show the catalog

Files land in ``<root>/<agency>/<YYYY-MM-DD>/`` and ``<root>/manifest.csv``.
Manual sources (INDECI) are read from ``<root>/_inbox/<agency>/``.
"""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from pathlib import Path

from core.container import build_raw_ingestion_service
from core.modules.raw_ingestion import IngestionOutcome, OutcomeStatus, RawIngestionService

DEFAULT_ROOT = Path("data/raw")
_ICONS = {
    OutcomeStatus.STORED: "OK  ",
    OutcomeStatus.UNCHANGED: "=   ",
    OutcomeStatus.MISSING: "FALTA",
    OutcomeStatus.FAILED: "ERROR",
}


def _print_outcome(outcome: IngestionOutcome) -> None:
    print(f"[{_ICONS[outcome.status]}] {outcome.source_key}: {outcome.message}", flush=True)


def _print_catalog(service: RawIngestionService) -> None:
    for spec in service.catalog:
        print(f"{spec.key:<42} {spec.agency:<9} {spec.method.value:<7} {spec.title}")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Descarga los datos crudos de fuentes publicas")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="carpeta destino")
    parser.add_argument("--only", nargs="+", metavar="KEY", help="solo estas fuentes")
    parser.add_argument("--list", action="store_true", help="lista las fuentes y sale")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    service = build_raw_ingestion_service(args.root)
    if args.list:
        _print_catalog(service)
        return 0
    print(f"Destino: {args.root.resolve()}", flush=True)
    outcomes = asyncio.run(service.ingest(args.only, on_outcome=_print_outcome))
    counts = {status: sum(o.status is status for o in outcomes) for status in OutcomeStatus}
    print(
        f"\nGuardados {counts[OutcomeStatus.STORED]}, sin cambios "
        f"{counts[OutcomeStatus.UNCHANGED]}, pendientes manuales "
        f"{counts[OutcomeStatus.MISSING]}, con error {counts[OutcomeStatus.FAILED]}. "
        f"Manifiesto: {(args.root / 'manifest.csv').resolve()}"
    )
    ok = counts[OutcomeStatus.FAILED] == 0 and counts[OutcomeStatus.MISSING] == 0
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
