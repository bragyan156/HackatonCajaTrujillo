"""Write results.csv, results.md, best_model.joblib, shap_top15.csv, calibration.csv and
metrics_by_segment.csv under the report's output directory."""

import csv
import math
from collections.abc import Mapping
from pathlib import Path

import joblib

from core.modules.risk_model.application.ports import FittedModelPort
from core.modules.risk_model.domain.entities import ExperimentReport, ModelResult
from core.modules.risk_model.domain.metrics import MetricSet

SUMMARY_METRICS: tuple[str, ...] = (
    "roc_auc",
    "pr_auc",
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall",
    "specificity",
    "f1",
    "cohen_kappa",
    "mcc",
    "csi",
    "brier",
    "log_loss",
)
HEADERS = {
    "roc_auc": "ROC-AUC",
    "pr_auc": "PR-AUC",
    "accuracy": "Acc",
    "balanced_accuracy": "Bal. acc",
    "precision": "Prec",
    "recall": "Recall",
    "specificity": "Espec",
    "f1": "F1",
    "cohen_kappa": "Kappa",
    "mcc": "MCC",
    "csi": "CSI",
    "brier": "Brier",
    "log_loss": "Log loss",
}


def _num(value: float | int) -> str:
    if isinstance(value, int):
        return str(value)
    return "" if math.isnan(value) else f"{value:.6g}"


def _cell(value: float) -> str:
    return "n/a" if math.isnan(value) else f"{value:.3f}"


def _seconds(value: float) -> str:
    return f"{value:,.1f}"


def _rows(result: ModelResult) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    pairs: list[tuple[str, MetricSet | None]] = [("valid", result.valid), ("test", result.test)]
    for split, metrics in pairs:
        if metrics is None:
            continue
        row = {
            "modelo": result.name,
            "nombre": result.info.label,
            "tipo": result.info.kind,
            "origen": result.info.origin,
            "desbalance": result.info.imbalance,
            "particion": split,
            **{name: _num(value) for name, value in metrics.as_dict().items()},
            "tiempo_entrenamiento_s": f"{result.train_seconds:.2f}",
            "tiempo_busqueda_s": f"{result.tuning_seconds:.2f}",
            "pruebas": str(result.trials),
            "filas_entrenamiento": str(result.rows_used),
            "hiperparametros": "; ".join(f"{k}={v}" for k, v in result.best_params.items()),
            "notas": " | ".join(result.notes),
        }
        out.append(row)
    return out


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _table(results: list[ModelResult], split: str) -> list[str]:
    head = ["Modelo", "Origen", *(HEADERS[m] for m in SUMMARY_METRICS), "Umbral", "Tiempo (s)"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in results:
        metrics = r.valid if split == "valid" else r.test
        if metrics is None:
            continue
        cells = [
            r.info.label,
            r.info.origin,
            *(_cell(getattr(metrics, m)) for m in SUMMARY_METRICS),
            f"{r.threshold:.4g}",
            _seconds(r.train_seconds),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def render_markdown(report: ExperimentReport) -> str:
    by_test = sorted(
        report.results,
        key=lambda r: -1.0 if r.test is None or math.isnan(r.test.pr_auc) else r.test.pr_auc,
        reverse=True,
    )
    by_valid = sorted(
        report.results,
        key=lambda r: -1.0 if math.isnan(r.valid.pr_auc) else r.valid.pr_auc,
        reverse=True,
    )
    w = report.winner
    lines = [
        f"# Experimentos de modelo de riesgo ({report.created_at})",
        "",
        f"- Dataset: `{report.dataset_path}`",
        f"- Filas: {report.rows_by_split} | tasa de positivos: "
        + ", ".join(f"{k} {v:.1%}" for k, v in report.positive_rate_by_split.items()),
        f"- Variables: {len(report.features)}",
        "",
        "## Modelo ganador",
        "",
        f"**{w.info.label}** ({w.info.origin}): {report.selection.reason}.",
        "",
        f"- Umbral (max F1 en valid): {w.threshold:.4g}",
        f"- Desbalance: {w.info.imbalance}",
        f"- Hiperparámetros: {', '.join(f'{k}={v}' for k, v in w.best_params.items())}",
        "",
        "## Test (ordenado por PR-AUC)",
        "",
        *_table(by_test, "test"),
        "",
        "## Valid (ordenado por PR-AUC; aquí se elige)",
        "",
        *_table(by_valid, "valid"),
        "",
    ]
    if report.shap_top:
        lines += [
            "## SHAP del ganador (test)",
            "",
            f"Método: {report.shap_top[0].method}",
            "",
            "| # | Variable | media abs(SHAP) |",
            "|---|---|---|",
        ]
        lines += [
            f"| {i} | {f.feature} | {f.mean_abs_shap:.4g} |"
            for i, f in enumerate(report.shap_top, start=1)
        ]
        lines.append("")
    if report.segments:
        lines += [
            "## Ganador por región y año (test)",
            "",
            "| Segmento | Filas | Positivos | PR-AUC | ROC-AUC | Precisión | Recall | F1 | CSI |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for s in report.segments:
            m = s.metrics
            lines.append(
                f"| {s.kind}: {s.segment} | {m.rows} | {m.positives} | {_cell(m.pr_auc)} | "
                f"{_cell(m.roc_auc)} | {_cell(m.precision)} | {_cell(m.recall)} | "
                f"{_cell(m.f1)} | {_cell(m.csi)} |"
            )
        lines.append("")
    notes = [f"- {r.info.label}: {n}" for r in report.results for n in r.notes]
    if notes:
        lines += ["## Notas", "", *notes, ""]
    return "\n".join(lines)


class FileExperimentWriter:
    def write(
        self, report: ExperimentReport, best_model: FittedModelPort, extra: Mapping[str, object]
    ) -> list[str]:
        out = Path(report.output_dir)
        out.mkdir(parents=True, exist_ok=True)
        written: list[Path] = []

        results = out / "results.csv"
        _write_csv(results, [row for r in report.results for row in _rows(r)])
        written.append(results)

        md = out / "results.md"
        md.write_text(render_markdown(report), encoding="utf-8")
        written.append(md)

        model = out / "best_model.joblib"
        joblib.dump({"model": best_model.artifact(), **extra}, model)
        written.append(model)

        if report.shap_top:
            shap_path = out / "shap_top15.csv"
            _write_csv(
                shap_path,
                [
                    {
                        "rank": str(i),
                        "variable": f.feature,
                        "mean_abs_shap": _num(f.mean_abs_shap),
                        "metodo": f.method,
                    }
                    for i, f in enumerate(report.shap_top, start=1)
                ],
            )
            written.append(shap_path)

        if report.calibration:
            cal = out / "calibration.csv"
            _write_csv(
                cal,
                [
                    {
                        "bin_desde": _num(b.lower),
                        "bin_hasta": _num(b.upper),
                        "filas": str(b.rows),
                        "prob_media_predicha": _num(b.mean_predicted),
                        "tasa_observada": _num(b.observed_rate),
                    }
                    for b in report.calibration
                ],
            )
            written.append(cal)

        if report.segments:
            seg = out / "metrics_by_segment.csv"
            _write_csv(
                seg,
                [
                    {
                        "tipo": s.kind,
                        "segmento": s.segment,
                        **{n: _num(v) for n, v in s.metrics.as_dict().items()},
                    }
                    for s in report.segments
                ],
            )
            written.append(seg)
        return [str(p) for p in written]
