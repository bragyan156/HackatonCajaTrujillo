"""Train the forecast models (1 to 6 months ahead) with calibrated probabilities.

    pnpm model:train-forecast
    pnpm model:train-forecast -- --horizons 1 --trials 3
    pnpm model:train-forecast -- --horizons 4 5 6 --only catboost --trials 4

Sin pnpm: ``python -m uv run --package worker python -m worker.train_risk_forecast``.

Each horizon runs the model comparison with forecast features (only data known before the
month) into ``<experiments>/h<N>/<YYYY-MM-DD>/`` and saves the calibrated winner to
``<models>/h<N>.joblib`` (+ ``h<N>.json`` with its metrics).
"""

import argparse
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from core.container import build_risk_forecast_training_service
from core.modules.risk_model import FORECAST_ML_MODELS, MAX_HORIZON
from worker.run_risk_experiments import DEFAULT_DATASETS, latest_dataset

DEFAULT_EXPERIMENTS = Path("data/experiments/pronostico")
DEFAULT_MODELS = Path("data/models/risk_forecast")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Entrena los modelos de pronóstico de riesgo")
    parser.add_argument("--dataset", type=Path, help="dataset.parquet (por defecto, el último)")
    parser.add_argument("--datasets", type=Path, default=DEFAULT_DATASETS)
    parser.add_argument("--experiments", type=Path, default=DEFAULT_EXPERIMENTS)
    parser.add_argument("--models", type=Path, default=DEFAULT_MODELS)
    parser.add_argument(
        "--horizons",
        type=int,
        nargs="+",
        default=list(range(1, MAX_HORIZON + 1)),
        choices=range(1, MAX_HORIZON + 1),
        help="meses de anticipación a entrenar",
    )
    parser.add_argument("--trials", type=int, default=8, help="máximo de pruebas por modelo")
    parser.add_argument(
        "--only",
        nargs="+",
        choices=FORECAST_ML_MODELS,
        help="compara solo estas familias de modelos (las líneas base siempre corren)",
    )
    args = parser.parse_args(argv)
    if args.trials < 1:
        parser.error("--trials debe ser >= 1")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    dataset = args.dataset or latest_dataset(args.datasets)
    service = build_risk_forecast_training_service(
        dataset, args.experiments, args.models, max_trials=args.trials, only=args.only
    )
    print(f"Dataset: {dataset.resolve()}", flush=True)
    for horizon in sorted(set(args.horizons)):
        started = time.perf_counter()
        print(f"\n=== Pronóstico a {horizon} mes(es) ===", flush=True)
        summary, _ = service.train(horizon, progress=lambda msg: print(msg, flush=True))
        check = summary.check
        print(
            f"Listo en {time.perf_counter() - started:.0f} s. Modelo: {summary.model_label}\n"
            f"  test (ranking): PR-AUC {summary.test.pr_auc:.3f} | ROC-AUC "
            f"{summary.test.roc_auc:.3f}\n"
            f"  probabilidad en {summary.check_year} (calibrada sin ese año): Brier "
            f"{check.brier:.3f} | recall {check.recall:.3f} | precisión {check.precision:.3f}\n"
            f"  alerta si probabilidad >= {summary.alert_threshold:.1%}; tasa habitual "
            f"{summary.base_rate:.1%}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
