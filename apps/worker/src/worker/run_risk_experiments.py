"""Compare the candidate risk models and pick the best one.

    pnpm model:experiment
    pnpm model:experiment -- --trials 5 --only xgboost lightgbm persistencia

Sin pnpm: ``python -m uv run --package worker python -m worker.run_risk_experiments``.

Reads the newest ``data/processed/risk_dataset/<date>/dataset.parquet`` (or ``--dataset``) and
writes ``results.csv``, ``results.md``, ``best_model.joblib``, ``shap_top15.csv``,
``calibration.csv`` and ``metrics_by_segment.csv`` to ``<out>/<YYYY-MM-DD>/``.
"""

import argparse
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from core.container import build_risk_model_service
from core.modules.risk_model import candidate_names

DEFAULT_DATASETS = Path("data/processed/risk_dataset")
DEFAULT_OUT = Path("data/experiments")


def latest_dataset(root: Path) -> Path:
    """The ``dataset.parquet`` in the newest dated folder under ``root``."""
    found = sorted(root.glob("*/dataset.parquet"))
    if not found:
        raise FileNotFoundError(
            f"no hay dataset en {root}; corre antes `pnpm dataset:build` o pasa --dataset"
        )
    return found[-1]


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compara modelos de riesgo y elige el mejor")
    parser.add_argument(
        "--dataset", type=Path, help="ruta a dataset.parquet (por defecto, el último)"
    )
    parser.add_argument(
        "--datasets", type=Path, default=DEFAULT_DATASETS, help="carpeta de datasets"
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="carpeta de salida")
    parser.add_argument("--trials", type=int, default=20, help="máximo de pruebas por modelo")
    parser.add_argument(
        "--maxent-rows", type=int, default=50_000, help="filas de la submuestra para Maxent"
    )
    parser.add_argument(
        "--shap-rows",
        type=int,
        default=2000,
        help="filas de test para SHAP del ganador (0 = sin SHAP)",
    )
    parser.add_argument(
        "--only", nargs="+", choices=candidate_names(), help="correr solo estos modelos"
    )
    args = parser.parse_args(argv)
    if args.trials < 1:
        parser.error("--trials debe ser >= 1")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    dataset = args.dataset or latest_dataset(args.datasets)
    service = build_risk_model_service(
        dataset,
        args.out,
        max_trials=args.trials,
        maxent_rows=args.maxent_rows,
        shap_rows=args.shap_rows,
        only=args.only,
    )
    started = time.perf_counter()
    print(f"Dataset: {dataset.resolve()}", flush=True)
    report = service.run(progress=lambda msg: print(msg, flush=True))
    winner = report.winner
    print(f"Listo en {time.perf_counter() - started:.0f} s")
    print(f"Mejor modelo: {winner.info.label} ({report.selection.reason})")
    if winner.test is not None:
        print(
            f"Test: PR-AUC {winner.test.pr_auc:.4f} | ROC-AUC {winner.test.roc_auc:.4f} | "
            f"F1 {winner.test.f1:.4f} | MCC {winner.test.mcc:.4f} | umbral {winner.threshold:.4g}"
        )
    print(f"Resultados: {Path(report.output_dir).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
