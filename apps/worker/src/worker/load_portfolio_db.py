"""Load the synthetic portfolio and its provision forecast into the database (DATABASE_URL).

    pnpm portfolio:load-db                 # trial run: writes, then rolls back
    pnpm portfolio:load-db --confirmar     # writes for real (also: -- --confirmar)

Sin pnpm: ``python -m uv run --package worker python -m worker.load_portfolio_db``.

Fills distritos, catalogo_rubros, agencias, asesores, clientes, creditos,
historial_pagos_mensual, endeudamiento_externo, evaluaciones_riesgo,
clima_distrito_mensual and the model run (pronostico_provision_corrida, _credito, _zona and
_zona_mes, from migration 20261204120000). Re-runnable: rows are keyed by ids derived from the
portfolio codes, so a second run updates them instead of duplicating. Never deletes rows.
"""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from pathlib import Path

from core.config import Settings
from core.container import build_cartera_load_service
from core.modules.portfolio import CarteraLoadSummary
from worker.forecast_provisions import DEFAULT_PREDICTIONS
from worker.generate_portfolio import DEFAULT_PORTFOLIOS
from worker.run_risk_experiments import DEFAULT_DATASETS, latest_dataset
from worker.train_arrears import latest_portfolio


def latest_forecast(root: Path) -> Path:
    """The most recent ``<root>/<YYYY-MM>/`` holding a provision forecast."""
    candidates = sorted(p for p in root.glob("*") if (p / "resumen.json").is_file())
    if not candidates:
        raise SystemExit(
            f"No hay pronóstico en {root}. Calcúlalo con `pnpm model:forecast-provisions`."
        )
    return candidates[-1]


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Carga la cartera sintética en la base de datos")
    parser.add_argument(
        "--cartera", type=Path, help="carpeta de la cartera (por defecto, la última)"
    )
    parser.add_argument("--carteras", type=Path, default=DEFAULT_PORTFOLIOS)
    parser.add_argument(
        "--pronostico", type=Path, help="carpeta del pronóstico (por defecto, el último)"
    )
    parser.add_argument("--pronosticos", type=Path, default=DEFAULT_PREDICTIONS)
    parser.add_argument("--dataset", type=Path, help="dataset de clima (por defecto, el último)")
    parser.add_argument("--datasets", type=Path, default=DEFAULT_DATASETS)
    parser.add_argument(
        "--confirmar",
        action="store_true",
        help="guarda los cambios; sin esta opción todo se revierte al final",
    )
    # pnpm 12 forwards the `--` of `pnpm portfolio:load-db -- --confirmar` to the script.
    return parser.parse_args(list(argv[1:] if argv[:1] == ["--"] else argv))


def render(summary: CarteraLoadSummary) -> str:
    title = (
        "Cartera cargada en la base de datos"
        if summary.confirmado
        else "Prueba sin guardar (se revirtió todo; usa --confirmar para guardar)"
    )
    width = max(len(name) for name in summary.filas) if summary.filas else 0
    lines = [f"{title}. Último mes de datos: {summary.corte}"]
    lines += [f"  {name:<{width}}  {count:>9,}" for name, count in summary.filas.items()]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    service = build_cartera_load_service(
        Settings(),
        args.cartera or latest_portfolio(args.carteras),
        args.pronostico or latest_forecast(args.pronosticos),
        args.dataset or latest_dataset(args.datasets),
    )
    summary = asyncio.run(service.load(commit=args.confirmar))
    print(render(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
