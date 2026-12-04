"""Clean the raw files into the district x month training table.

    pnpm dataset:build
    pnpm dataset:build -- --raw data/raw --out data/processed/risk_dataset

Reads the latest version of each raw file in ``<raw>/manifest.csv`` (run ``pnpm raw:ingest``
first) and writes ``<out>/<YYYY-MM-DD>/dataset.parquet``, ``features.json`` and ``README.md``.
"""

import argparse
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from core.container import build_risk_dataset_service
from core.modules.risk_dataset import TARGET_COLUMN

DEFAULT_RAW = Path("data/raw")
DEFAULT_OUT = Path("data/processed/risk_dataset")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Arma el dataset distrito x mes para entrenar")
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW, help="carpeta de datos crudos")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="carpeta de salida")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    service = build_risk_dataset_service(args.raw, args.out)
    started = time.perf_counter()
    print(f"Leyendo crudos de {args.raw.resolve()} ...", flush=True)
    report = service.build()
    print(f"Listo en {time.perf_counter() - started:.0f} s")
    print(f"Dataset:   {Path(report.dataset_path).resolve()}")
    print(
        f"Filas:     {report.rows:,} ({report.districts} distritos x meses "
        f"{report.first_period} a {report.last_period})"
    )
    print(
        f"Objetivo:  {TARGET_COLUMN} = 1 en {report.positives:,} filas ({report.positive_rate:.1%})"
    )
    print(f"Variables: {len(report.features)}  | split: {report.rows_by_split}")
    for note in report.notes:
        print(f"  - {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
