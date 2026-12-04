"""Forecast, for the next 1..N months, the districts at risk, the affected clients and the
provision expense (gasto de provisiones) of the portfolio.

    pnpm model:forecast-provisions -- --meses 3
    pnpm model:forecast-provisions -- --meses 6 --estado critico alto --top 15

Sin pnpm: ``python -m uv run --package worker python -m worker.forecast_provisions --meses 3``.

Always computes and saves every window (1 to 6 months) under ``<salida>/<last data month>/``
(``pronostico_zona``, ``pronostico_zona_mes``, ``pronostico_credito`` and ``resumen.json``), so
the API and the map only read; ``--meses`` chooses what is printed here.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from core.container import build_provision_forecast_service
from core.modules.credit_risk import MAX_WINDOW, ProvisionForecastRun
from worker.generate_portfolio import DEFAULT_PORTFOLIOS
from worker.run_risk_experiments import DEFAULT_DATASETS, latest_dataset
from worker.train_arrears import DEFAULT_ARREARS_MODELS, latest_portfolio
from worker.train_risk_forecast import DEFAULT_MODELS as DEFAULT_FORECAST_MODELS

DEFAULT_PREDICTIONS = Path("data/predictions/provisiones")
STATES = ("critico", "alto", "medio", "bajo")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pronóstico de provisiones por clima")
    parser.add_argument("--meses", type=int, default=3, help=f"ventana de 1 a {MAX_WINDOW}")
    parser.add_argument("--estado", nargs="+", choices=STATES, help="filtra zonas por estado")
    parser.add_argument("--top", type=int, default=10, help="zonas y clientes a mostrar")
    parser.add_argument(
        "--cartera", type=Path, help="carpeta de la cartera (por defecto, la última)"
    )
    parser.add_argument("--carteras", type=Path, default=DEFAULT_PORTFOLIOS)
    parser.add_argument("--dataset", type=Path, help="dataset de clima (por defecto, el último)")
    parser.add_argument("--datasets", type=Path, default=DEFAULT_DATASETS)
    parser.add_argument("--modelos-clima", type=Path, default=DEFAULT_FORECAST_MODELS)
    parser.add_argument("--modelos", type=Path, default=DEFAULT_ARREARS_MODELS)
    parser.add_argument("--salida", type=Path, default=DEFAULT_PREDICTIONS)
    args = parser.parse_args(argv)
    if not 1 <= args.meses <= MAX_WINDOW:
        parser.error(f"--meses debe estar entre 1 y {MAX_WINDOW}")
    if args.top < 1:
        parser.error("--top debe ser >= 1")
    return args


def soles(value: float) -> str:
    return f"S/ {value:,.0f}"


def render(run: ProvisionForecastRun, months: int, states: Sequence[str] | None, top: int) -> str:
    total = run.totals_for(months)
    wanted = set(states or STATES)
    zones = [z for z in run.zones if z.meses == months and z.estado in wanted]
    credits = [c for c in run.credits if c.meses == months and c.estado_climatico in wanted]
    by_state = " | ".join(f"{k} {v}" for k, v in total.zonas_por_estado.items())
    expense = " | ".join(f"{k} {soles(v)}" for k, v in total.gasto_por_estado.items())
    lines = [
        f"Ventana: {total.periodo_desde} a {total.periodo_hasta} ({months} mes(es)); "
        f"datos hasta {run.data_until}.",
        f"Distritos por estado climático: {by_state}",
        f"Cartera: {total.clientes:,} clientes, {total.creditos:,} créditos, saldo "
        f"{soles(total.saldo_capital)}",
        f"Clientes afectados (P(deterioro) >= 50%): {total.clientes_afectados:,}",
        f"Provisión constituida hoy: {soles(total.provision_constituida)}",
        f"Provisión requerida esperada al final: {soles(total.provision_requerida_esperada)}",
        f"GASTO DE PROVISIONES ESPERADO: {soles(total.gasto_provisiones_esperado)}",
        f"  por estado de la zona: {expense}",
        "",
    ]
    with_clients = sorted(
        (z for z in zones if z.creditos > 0),
        key=lambda z: z.gasto_provisiones_esperado,
        reverse=True,
    )[:top]
    lines.append(
        f"{'Ubigeo':<7} {'Distrito':<22} {'Estado':<8} {'P.max':>6} {'Clientes':>8} "
        f"{'Afect.':>6} {'Gasto prov.':>13}"
    )
    for z in with_clients:
        lines.append(
            f"{z.ubigeo:<7} {z.distrito[:22]:<22} {z.estado:<8} {z.prob_max:>6.0%} "
            f"{z.clientes:>8} {z.clientes_afectados:>6} {soles(z.gasto_provisiones_esperado):>13}"
        )
    lines += ["", "Clientes con mayor gasto de provisiones esperado:"]
    lines.append(
        f"{'Cliente':<28} {'Distrito':<18} {'Rubro':<24} {'Atraso':>6} {'Cat. esp.':<10} "
        f"{'P.det.':>6} {'Gasto':>11}"
    )
    for c in sorted(credits, key=lambda c: c.gasto_provisiones_esperado, reverse=True)[:top]:
        lines.append(
            f"{c.nombre_cliente[:28]:<28} {c.distrito[:18]:<18} {c.rubro_actividad[:24]:<24} "
            f"{c.dias_atraso_actual:>6} {c.categoria_esperada:<10} {c.prob_deterioro:>6.0%} "
            f"{soles(c.gasto_provisiones_esperado):>11}"
        )
    lines += ["", "Archivos:"] + [f"  {f}" for f in run.files]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    dataset = args.dataset or latest_dataset(args.datasets)
    portfolio = args.cartera or latest_portfolio(args.carteras)
    service = build_provision_forecast_service(
        dataset, args.modelos_clima, args.modelos, args.salida
    )
    run = service.forecast(str(portfolio), MAX_WINDOW, progress=lambda m: print(m, flush=True))
    print(render(run, args.meses, args.estado, args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
