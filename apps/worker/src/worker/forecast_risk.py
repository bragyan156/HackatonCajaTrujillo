"""Forecast the rain-emergency risk of districts for a future month.

    pnpm model:forecast -- --mes 2026-02 --distritos 010101 200101 150101
    pnpm model:forecast -- --mes 2026-01 --top 20

Sin pnpm: ``python -m uv run --package worker python -m worker.forecast_risk --mes 2026-02 ...``.

The month must be 1 to 6 months after the last month of the dataset. Train the models first
with ``pnpm model:train-forecast``.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from core.container import build_risk_forecast_service
from core.modules.risk_model import DistrictForecast
from worker.run_risk_experiments import DEFAULT_DATASETS, latest_dataset
from worker.train_risk_forecast import DEFAULT_MODELS

LEVEL_LABEL = {"alto": "ALTO (alerta)", "medio": "medio", "bajo": "bajo"}


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pronóstico de riesgo por lluvias")
    parser.add_argument("--mes", required=True, help="mes a pronosticar, AAAA-MM")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--distritos", nargs="+", help="ubigeos de 6 dígitos")
    target.add_argument("--top", type=int, help="los N distritos con más riesgo del país")
    parser.add_argument("--dataset", type=Path, help="dataset.parquet (por defecto, el último)")
    parser.add_argument("--datasets", type=Path, default=DEFAULT_DATASETS)
    parser.add_argument("--models", type=Path, default=DEFAULT_MODELS)
    return parser.parse_args(argv)


def render(forecasts: Sequence[DistrictForecast]) -> str:
    if not forecasts:
        return "Sin resultados."
    first = forecasts[0]
    lines = [
        f"Pronóstico para {first.target_period} con datos hasta {first.data_until} "
        f"({first.horizon} mes(es) de anticipación).",
        f"Alerta si la probabilidad es >= {first.alert_threshold:.0%}; "
        f"un distrito-mes típico tiene {first.base_rate:.0%}.",
        "",
        f"{'Ubigeo':<7} {'Departamento':<14} {'Distrito':<26} {'Prob.':>6}  Nivel",
    ]
    for f in forecasts:
        lines.append(
            f"{f.ubigeo:<7} {f.departamento[:14]:<14} {f.distrito[:26]:<26} "
            f"{f.probability:>6.0%}  {LEVEL_LABEL.get(f.level, f.level)}"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    dataset = args.dataset or latest_dataset(args.datasets)
    service = build_risk_forecast_service(dataset, args.models)
    forecasts = service.predict(args.mes, args.distritos)
    if args.top is not None:
        forecasts = forecasts[: args.top]
    print(render(forecasts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
