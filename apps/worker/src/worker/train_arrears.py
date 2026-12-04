"""Train the arrears model (days-past-due bucket 1..6 months ahead) on the synthetic portfolio.

    pnpm model:train-arrears
    pnpm model:train-arrears -- --cartera data/synthetic/cartera/2026-12-04
    pnpm model:train-arrears -- --only lightgbm hist_gradient_boosting

Sin pnpm: ``python -m uv run --package worker python -m worker.train_arrears``.

Needs the portfolio (``pnpm portfolio:generate``) and the climate forecast models for 1..6
months (``pnpm model:train-forecast``). Compares the model families (logistic regression,
HistGradientBoosting, LightGBM, XGBoost, CatBoost) against a transition-matrix baseline, keeps
the best on the validation year and saves ``<modelos>/arrears_model.joblib`` and its report
``arrears_model.json``.
"""

import argparse
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from core.container import build_arrears_training_service
from core.modules.credit_risk import ARREARS_MODELS, ArrearsTrainingSummary
from worker.generate_portfolio import DEFAULT_PORTFOLIOS
from worker.run_risk_experiments import DEFAULT_DATASETS, latest_dataset
from worker.train_risk_forecast import DEFAULT_MODELS as DEFAULT_FORECAST_MODELS

DEFAULT_ARREARS_MODELS = Path("data/models/arrears")


def latest_portfolio(root: Path) -> Path:
    """The most recent ``<root>/<YYYY-MM-DD>/`` holding a portfolio."""
    candidates = sorted(p for p in root.glob("*") if (p / "snapshot_mensual.parquet").is_file())
    if not candidates:
        raise SystemExit(f"No hay cartera en {root}. Genérala con `pnpm portfolio:generate`.")
    return candidates[-1]


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Entrena el modelo de días de atraso")
    parser.add_argument(
        "--cartera", type=Path, help="carpeta de la cartera (por defecto, la última)"
    )
    parser.add_argument("--carteras", type=Path, default=DEFAULT_PORTFOLIOS)
    parser.add_argument("--dataset", type=Path, help="dataset de clima (por defecto, el último)")
    parser.add_argument("--datasets", type=Path, default=DEFAULT_DATASETS)
    parser.add_argument("--modelos-clima", type=Path, default=DEFAULT_FORECAST_MODELS)
    parser.add_argument("--modelos", type=Path, default=DEFAULT_ARREARS_MODELS)
    parser.add_argument(
        "--only",
        nargs="+",
        choices=ARREARS_MODELS,
        help="compara solo estas familias de modelos (por defecto, todas)",
    )
    return parser.parse_args(argv)


def render(summary: ArrearsTrainingSummary) -> str:
    m, b = summary.model, summary.baseline
    lines = []
    if summary.candidates:
        lines += [
            f"Comparación (ajustados con objetivo antes de {summary.valid_from}; validación = "
            f"{summary.valid_rows:,} filas emitidas desde {summary.valid_from}):",
            f"  {'modelo':<36}{'log loss':>10}{'AUC det.':>10}{'prov. vs real':>15}"
            f"{'log loss test':>15}{'seg.':>7}",
        ]
        if summary.baseline_valid is not None:
            v = summary.baseline_valid
            lines.append(
                f"  {'Matriz de transición (línea base)':<36}{v.log_loss:>10.4f}"
                f"{v.deterioration_auc:>10.3f}{v.provision_error_pct:>+15.1%}"
                f"{b.log_loss:>15.4f}{'-':>7}"
            )
        for c in sorted(summary.candidates, key=lambda c: c.valid.log_loss):
            mark = " *" if c.name == summary.model_name else ""
            lines.append(
                f"  {(c.label + mark)[:36]:<36}{c.valid.log_loss:>10.4f}"
                f"{c.valid.deterioration_auc:>10.3f}{c.valid.provision_error_pct:>+15.1%}"
                f"{c.test.log_loss:>15.4f}{c.fit_seconds:>7.0f}"
            )
        lines += ["  (* ganador: menor log loss en validación; se reentrena con todo)", ""]
    lines += [
        f"Modelo final: {summary.model_name}. Entrenado con {summary.train_rows:,} filas "
        f"(objetivo hasta {summary.train_until}); "
        f"evaluado con {summary.test_rows:,} (emitidas desde {summary.test_from}).",
        "",
        f"{'':<34}{'modelo':>10}{'línea base':>12}",
        f"{'Log loss (menor es mejor)':<34}{m.log_loss:>10.4f}{b.log_loss:>12.4f}",
        f"{'Acierto de tramo':<34}{m.bucket_accuracy:>10.1%}{b.bucket_accuracy:>12.1%}",
        f"{'Acierto de categoría SBS':<34}{m.category_accuracy:>10.1%}{b.category_accuracy:>12.1%}",
        f"{'AUC deterioro (Normal -> peor)':<34}{m.deterioration_auc:>10.3f}"
        f"{b.deterioration_auc:>12.3f}",
        f"{'Recall deterioro (P >= 50%)':<34}{m.deterioration_recall:>10.1%}"
        f"{b.deterioration_recall:>12.1%}",
        f"{'Provisión esperada vs real':<34}{m.provision_error_pct:>+10.1%}"
        f"{b.provision_error_pct:>+12.1%}",
        "",
        "Por horizonte (log loss modelo / línea base, AUC deterioro):",
    ]
    for h, metrics in sorted(summary.by_horizon.items()):
        lines.append(f"  {h} mes(es): {metrics.log_loss:.4f}  AUC {metrics.deterioration_auc:.3f}")
    lines += ["", "Qué pesa más (aumento del log loss al desordenar el grupo):"]
    for g in summary.importances:
        lines.append(f"  {g.group:<28} {g.log_loss_increase:+.4f}")
    if summary.feature_importances:
        lines += ["", "Variables más influyentes (una por una):"]
        for name, value in list(summary.feature_importances.items())[:12]:
            lines.append(f"  {name:<28} {value:+.4f}")
    lines += ["", "Efecto del clima por rubro (P(deterioro) con alerta - sin alerta):"]
    for rubro, effect in summary.rubro_effect.items():
        lines.append(f"  {rubro[:48]:<48} {effect:+.1%}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    dataset = args.dataset or latest_dataset(args.datasets)
    portfolio = args.cartera or latest_portfolio(args.carteras)
    service = build_arrears_training_service(
        dataset, args.modelos_clima, args.modelos, only=args.only
    )
    print(f"Cartera: {portfolio.resolve()}\nClima: {dataset.resolve()}", flush=True)
    started = time.perf_counter()
    summary, paths = service.train(str(portfolio), progress=lambda m: print(m, flush=True))
    print(f"\nListo en {time.perf_counter() - started:.0f} s.\n")
    print(render(summary))
    for path in paths:
        print(f"Guardado: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
