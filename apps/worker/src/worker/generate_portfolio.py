"""Generate the synthetic credit portfolio (no real client data).

    pnpm portfolio:generate
    pnpm portfolio:generate -- --clientes 5000 --semilla 7

Sin pnpm: ``python -m uv run --package worker python -m worker.generate_portfolio``.

Writes ``clientes``, ``creditos``, ``snapshot_mensual`` and ``asesores`` (parquet) under
``<salida>/<YYYY-MM-DD>/``. The climate (real INDECI emergencies and SENAMHI rain) of the latest
risk dataset decides when and where clients lose income.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from core.container import build_portfolio_service
from core.modules.credit_risk import PortfolioSettings, PortfolioSummary
from worker.run_risk_experiments import DEFAULT_DATASETS, latest_dataset

DEFAULT_PORTFOLIOS = Path("data/synthetic/cartera")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Genera la cartera sintética de créditos")
    parser.add_argument("--clientes", type=int, default=3000)
    parser.add_argument("--desde", default="2021-01", help="primer mes, AAAA-MM")
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--dataset", type=Path, help="dataset de clima (por defecto, el último)")
    parser.add_argument("--datasets", type=Path, default=DEFAULT_DATASETS)
    parser.add_argument("--salida", type=Path, default=DEFAULT_PORTFOLIOS)
    args = parser.parse_args(argv)
    if args.clientes < 10:
        parser.error("--clientes debe ser >= 10")
    return args


def render(summary: PortfolioSummary) -> str:
    shares = " | ".join(f"{k} {v:.1%}" for k, v in summary.last_month_categories.items())
    return (
        f"Cartera sintética en {summary.output_dir}\n"
        f"  {summary.clients:,} clientes, {summary.credits:,} créditos, "
        f"{summary.snapshot_rows:,} filas mensuales ({summary.first_period} a "
        f"{summary.last_period})\n"
        f"  Categorías en {summary.last_period}: {shares}\n"
        f"  Créditos con más de 30 días de atraso: {summary.arrears_over_30:.1%}"
    )


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    dataset = args.dataset or latest_dataset(args.datasets)
    service = build_portfolio_service(dataset, args.salida)
    summary = service.generate(
        PortfolioSettings(clients=args.clientes, first_period=args.desde, seed=args.semilla)
    )
    print(render(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
