"""Charts of the models: model comparisons, metrics and what influenced each model.

    pnpm model:report
    pnpm model:report -- --salida data/reports/modelos

Sin pnpm: ``python -m uv run --package worker python -m worker.report_models``.

Reads what training and the forecast left on disk (``arrears_model.json``, ``h<N>.json`` and
their experiment folders, the last provision forecast and the last portfolio) and writes PNG
charts (default ``docs/research/img/modelos/``).
"""

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import polars as pl

from core.modules.credit_risk import hidden_exposure_by_rubro
from worker.forecast_provisions import DEFAULT_PREDICTIONS
from worker.generate_portfolio import DEFAULT_PORTFOLIOS
from worker.train_arrears import DEFAULT_ARREARS_MODELS, latest_portfolio
from worker.train_risk_forecast import DEFAULT_MODELS as DEFAULT_FORECAST_MODELS

DEFAULT_OUTPUT = Path("docs/research/img/modelos")

# Reference palette (light mode): one highlight hue, neutral grays, status colors for states.
BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
VIOLET = "#6a4ce2"
GRAY = "#b8b8b8"
LIGHT_GRAY = "#dedede"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#ececec"
STATE_COLORS = {
    "critico": "#dc3c3d",
    "alto": "#f18a59",
    "medio": "#fbb315",
    "bajo": "#0aac23",
    "sin_dato": "#d0d0d0",
}
STATE_LABELS = {
    "critico": "Crítico",
    "alto": "Alto",
    "medio": "Medio",
    "bajo": "Bajo",
    "sin_dato": "Sin dato",
}


def _plt() -> Any:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT_2,
            "axes.titlecolor": TEXT,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": TEXT_2,
            "ytick.color": TEXT_2,
            "font.size": 9,
            "legend.frameon": False,
            "savefig.dpi": 150,
            "savefig.bbox": "tight",
            "figure.constrained_layout.use": True,
        }
    )
    return plt


def _save(fig: Any, out: Path, name: str, title: str, note: str = "") -> Path:
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, fontweight="bold", color=TEXT)
    if note:
        fig.text(0.01, -0.02, note, ha="left", va="top", fontsize=8, color=TEXT_2, wrap=True)
    path = out / name
    fig.savefig(path)
    _plt().close(fig)
    return path


def _hbars(
    ax: Any,
    labels: Sequence[str],
    values: Sequence[float],
    colors: Sequence[str],
    fmt: str,
    *,
    xlabel: str = "",
) -> None:
    y = list(range(len(labels)))
    ax.barh(y, values, color=colors, height=0.62, zorder=2)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(xlabel)
    span = max((abs(v) for v in values), default=1.0) or 1.0
    for yi, v in zip(y, values, strict=True):
        ax.text(
            v + span * 0.015 * (1 if v >= 0 else -1),
            yi,
            format(v, fmt),
            va="center",
            ha="left" if v >= 0 else "right",
            fontsize=8,
            color=TEXT,
        )
    ax.set_xlim(min(0.0, min(values, default=0.0) * 1.25), max(values, default=1.0) * 1.22)


# --- arrears model ---------------------------------------------------------------------------


def arrears_charts(report: dict[str, Any], out: Path) -> list[Path]:
    plt = _plt()
    paths = []
    winner = report["model_name"]
    candidates = sorted(report.get("candidates") or [], key=lambda c: c["valid"]["log_loss"])
    base = report.get("baseline_valid")
    if candidates and base:
        rows = [(c["label"], c["valid"], c["name"] == winner) for c in candidates]
        rows.append(("Matriz de transición (línea base)", base, False))
        labels = [r[0] + ("  ★" if r[2] else "") for r in rows]
        colors = [BLUE if r[2] else (LIGHT_GRAY if "base" in r[0] else GRAY) for r in rows]
        fig, axes = plt.subplots(1, 3, figsize=(14, 3.6), sharey=True)
        _hbars(axes[0], labels, [r[1]["log_loss"] for r in rows], colors, ".4f")
        axes[0].set_title("Log loss (menor es mejor)")
        _hbars(axes[1], labels, [r[1]["deterioration_auc"] for r in rows], colors, ".3f")
        axes[1].set_title("AUC de deterioro (mayor es mejor)")
        errors = [
            100 * (r[1]["expected_provision"] / r[1]["realized_provision"] - 1)
            if r[1]["realized_provision"]
            else 0.0
            for r in rows
        ]
        _hbars(axes[2], labels, errors, colors, "+.1f")
        axes[2].set_title("Provisión esperada vs real, % (cerca de 0)")
        axes[2].axvline(0, color=TEXT_2, linewidth=0.8)
        paths.append(
            _save(
                fig,
                out,
                "atraso_comparacion_modelos.png",
                "Modelo de días de atraso: comparación de modelos (validación "
                f"{report['valid_from']} a {report['train_until']})",
                "Cada modelo se ajustó con los meses anteriores y se evaluó en el último año de "
                "entrenamiento, que no vio. ★ = ganador (menor log loss), reentrenado con todo el "
                "periodo. Línea base: P(tramo en t+h | tramo hoy), sin datos del cliente ni clima.",
            )
        )

    by_h = report.get("by_horizon") or {}
    by_hb = report.get("by_horizon_baseline") or {}
    if by_h:
        hs = sorted(int(h) for h in by_h)
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
        for ax, key, title in (
            (axes[0], "log_loss", "Log loss por horizonte (menor es mejor)"),
            (axes[1], "deterioration_auc", "AUC de deterioro por horizonte"),
        ):
            model = [by_h[str(h)][key] for h in hs]
            ax.plot(hs, model, color=BLUE, linewidth=2, marker="o", markersize=6, label="Modelo")
            if by_hb:
                baseline = [by_hb[str(h)][key] for h in hs]
                ax.plot(
                    hs,
                    baseline,
                    color=ORANGE,
                    linewidth=2,
                    marker="o",
                    markersize=6,
                    label="Línea base",
                )
                ax.annotate(
                    "Línea base",
                    (hs[-1], baseline[-1]),
                    xytext=(6, 0),
                    textcoords="offset points",
                    va="center",
                    fontsize=8,
                    color=TEXT,
                )
            ax.annotate(
                "Modelo",
                (hs[-1], model[-1]),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                fontsize=8,
                color=TEXT,
            )
            ax.set_xticks(hs, [f"{h} m" for h in hs])
            ax.set_xlim(hs[0] - 0.3, hs[-1] + 0.9)
            ax.set_title(title)
            ax.legend(loc="best", fontsize=8)
        paths.append(
            _save(
                fig,
                out,
                "atraso_metricas_por_horizonte.png",
                f"Modelo de atraso en prueba (créditos emitidos desde {report['test_from']})",
                "Horizonte = meses hacia adelante. AUC de deterioro: qué tan bien ordena a los "
                "clientes Normal que pasan a una categoría peor.",
            )
        )

    groups = report.get("importances") or []
    if groups:
        fig, ax = plt.subplots(figsize=(8, 3.8))
        names = [g["group"] for g in groups]
        values = [g["log_loss_increase"] for g in groups]
        colors = [BLUE if "clima" in n else GRAY for n in names]
        _hbars(ax, names, values, colors, "+.4f", xlabel="aumento del log loss al desordenarlo")
        paths.append(
            _save(
                fig,
                out,
                "atraso_importancia_grupos.png",
                "¿Qué datos pesan más en el modelo de atraso? (por grupo)",
                "Importancia por permutación en prueba: cuánto empeora el modelo si se desordena "
                "ese grupo de variables. En azul, los grupos de clima.",
            )
        )

    singles = report.get("feature_importances") or {}
    if singles:
        top = list(singles.items())[:15]
        fig, ax = plt.subplots(figsize=(8, 4.6))
        names = [n for n, _ in top]
        colors = [BLUE if n.startswith(("clima", "emergencia")) else GRAY for n in names]
        _hbars(ax, names, [v for _, v in top], colors, "+.4f", xlabel="aumento del log loss")
        paths.append(
            _save(
                fig,
                out,
                "atraso_importancia_variables.png",
                "Las 15 variables más influyentes del modelo de atraso",
                "Permutación de cada variable por separado. En azul, variables de clima.",
            )
        )

    effect = report.get("rubro_effect") or {}
    if effect:
        hidden = hidden_exposure_by_rubro()
        names = list(effect)
        fig, axes = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1.5, 1]})
        _hbars(
            axes[0],
            [n[:44] for n in names],
            [100 * effect[n] for n in names],
            [BLUE] * len(names),
            "+.1f",
            xlabel="puntos de probabilidad de deterioro",
        )
        axes[0].set_title("P(deterioro) con alerta climática - sin alerta")
        shared = [n for n in names if n in hidden]
        axes[1].scatter(
            [hidden[n] for n in shared],
            [100 * effect[n] for n in shared],
            s=60,
            color=BLUE,
            edgecolor="white",
            linewidth=1.5,
            zorder=3,
        )
        top = sorted(shared, key=lambda n: -effect[n])[:2]
        extremes = [max(shared, key=lambda n: hidden[n]), min(shared, key=lambda n: hidden[n])]
        for n in dict.fromkeys(top + extremes):
            right = hidden[n] < 0.8
            axes[1].annotate(
                n.split(" (")[0][:28],
                (hidden[n], 100 * effect[n]),
                xytext=(6 if right else -6, 4 if right else -10),
                textcoords="offset points",
                ha="left" if right else "right",
                fontsize=7,
                color=TEXT,
            )
        corr = _spearman([hidden[n] for n in shared], [effect[n] for n in shared])
        axes[1].set_xlabel("exposición oculta del rubro en el generador (0 a 1)")
        axes[1].set_ylabel("efecto aprendido (puntos)")
        axes[1].set_title(f"¿Lo descubrió el modelo? Spearman = {corr:.2f}")
        paths.append(
            _save(
                fig,
                out,
                "atraso_efecto_clima_por_rubro.png",
                "Efecto del clima por rubro aprendido por el modelo",
                "Izquierda: mismos créditos Normal, se cambia solo el pronóstico de clima (alerta "
                "vs calma). Derecha: la exposición al clima de cada rubro es secreta (el modelo no "
                "la ve); si el efecto aprendido sube con ella, el modelo la descubrió solo.",
            )
        )
    return paths


def _spearman(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) < 3:
        return float("nan")
    ra = pl.Series(a).rank().to_list()
    rb = pl.Series(b).rank().to_list()
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb, strict=True))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return cov / (va * vb) if va and vb else float("nan")


# --- climate model ---------------------------------------------------------------------------


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _experiment_dir(report: dict[str, Any]) -> Path:
    return Path(str(report.get("experiment_dir", "")).replace("\\", "/"))


def climate_charts(reports: list[dict[str, Any]], out: Path) -> list[Path]:
    if not reports:
        return []
    plt = _plt()
    paths = []
    horizons = [int(r["horizon"]) for r in reports]
    table: dict[str, dict[int, float]] = {}
    for r in reports:
        for row in _read_csv(_experiment_dir(r) / "results.csv"):
            if row.get("particion") == "valid":
                table.setdefault(row["nombre"], {})[int(r["horizon"])] = float(row["pr_auc"])
    if table:
        models = sorted(table, key=lambda m: -max(table[m].values()))
        fig, ax = plt.subplots(figsize=(1.2 * len(horizons) + 4, 0.42 * len(models) + 1.6))
        grid = [[table[m].get(h, float("nan")) for h in horizons] for m in models]
        image = ax.imshow(
            grid,
            cmap="Blues",
            vmin=0,
            vmax=max(max(v.values()) for v in table.values()),
            aspect="auto",
        )
        ax.set_xticks(
            range(len(horizons)), [f"{h} mes" + ("es" if h > 1 else "") for h in horizons]
        )
        ax.set_yticks(range(len(models)), models)
        ax.grid(False)
        for i, cells in enumerate(grid):
            for j, value in enumerate(cells):
                if value == value:  # not NaN
                    winner = reports[j]["model_label"] == models[i]
                    ax.text(
                        j,
                        i,
                        f"{value:.3f}" + (" ★" if winner else ""),
                        ha="center",
                        va="center",
                        fontsize=8,
                        color="white" if value > 0.25 else TEXT,
                        fontweight="bold" if winner else "normal",
                    )
                else:
                    ax.text(j, i, "—", ha="center", va="center", fontsize=8, color=TEXT_2)
        fig.colorbar(image, ax=ax, fraction=0.03, pad=0.02, label="PR-AUC validación")
        paths.append(
            _save(
                fig,
                out,
                "clima_comparacion_modelos.png",
                "Modelo de clima: comparación de modelos (PR-AUC en validación)",
                "Probabilidad de emergencia por lluvias en el distrito N meses adelante. ★ = "
                "ganador de cada horizonte. 4 a 6 meses: solo CatBoost (ganó 1 a 3) y las líneas "
                "base. —: no se entrenó.",
            )
        )

    fig, ax = plt.subplots(figsize=(9, 3.8))
    series = (
        ("ROC-AUC prueba", "test", "roc_auc", BLUE),
        ("PR-AUC prueba", "test", "pr_auc", ORANGE),
        ("Recall 2025", "check", "recall", AQUA),
        ("Precisión 2025", "check", "precision", VIOLET),
    )
    for label, part, key, color in series:
        values = [float(r[part][key]) for r in reports]
        ax.plot(horizons, values, color=color, linewidth=2, marker="o", markersize=6, label=label)
        ax.annotate(
            label,
            (horizons[-1], values[-1]),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            fontsize=8,
            color=TEXT,
        )
    ax.set_xticks(horizons, [f"{h} m" for h in horizons])
    ax.set_xlim(horizons[0] - 0.3, horizons[-1] + 1.4)
    ax.set_ylim(0, 1)
    ax.legend(loc="lower left", ncols=4, fontsize=8)
    paths.append(
        _save(
            fig,
            out,
            "clima_metricas_por_horizonte.png",
            "Modelo de clima ganador por horizonte",
            "Prueba: 2024-2025 sin ver. Recall y precisión en 2025 con el umbral de alerta de "
            "cada horizonte (probabilidad calibrada sin ese año).",
        )
    )

    shap = _read_csv(_experiment_dir(reports[0]) / "shap_top15.csv")
    if shap:
        fig, ax = plt.subplots(figsize=(8, 4.6))
        names = [row["variable"] for row in shap]
        values = [float(row["mean_abs_shap"]) for row in shap]
        _hbars(ax, names, values, [BLUE] * len(names), ".3f", xlabel="|SHAP| medio")
        paths.append(
            _save(
                fig,
                out,
                "clima_importancia_variables.png",
                f"¿Qué datos pesan más en el modelo de clima? ({reports[0]['model_label']}, 1 mes)",
                "Valor SHAP absoluto medio en 2000 filas de prueba.",
            )
        )
    return paths


# --- forecast and portfolio ------------------------------------------------------------------


def forecast_charts(directory: Path, out: Path) -> list[Path]:
    plt = _plt()
    paths = []
    zones = pl.read_parquet(directory / "pronostico_zona.parquet")
    summary = json.loads((directory / "resumen.json").read_text(encoding="utf-8"))
    states = [s for s in STATE_COLORS if s in set(zones["estado"].to_list())]

    windows = (1, 3, 6)
    fig, axes = plt.subplots(1, len(windows), figsize=(15, 6.2), sharex=True, sharey=True)
    for ax, window in zip(axes, windows, strict=True):
        z = zones.filter(pl.col("meses") == window)
        for state in reversed(states):
            part = z.filter(pl.col("estado") == state)
            ax.scatter(
                part["longitud"].to_list(),
                part["latitud"].to_list(),
                s=7,
                color=STATE_COLORS[state],
                label=f"{STATE_LABELS[state]} ({part.height})",
                linewidth=0,
                zorder=2,
            )
        with_clients = z.filter(pl.col("clientes") > 0)
        gasto = with_clients["gasto_provisiones_esperado"].clip(lower_bound=0).to_list()
        top = max(gasto, default=1.0) or 1.0
        ax.scatter(
            with_clients["longitud"].to_list(),
            with_clients["latitud"].to_list(),
            s=[10 + 250 * g / top for g in gasto],
            facecolor="none",
            edgecolor=TEXT,
            linewidth=0.7,
            zorder=3,
        )
        ax.set_title(f"Próximos {window} mes{'es' if window > 1 else ''}")
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.legend(loc="lower left", fontsize=7, markerscale=2)
    paths.append(
        _save(
            fig,
            out,
            "pronostico_mapa_estado_climatico.png",
            f"Estado climático de los 1,891 distritos (datos hasta {summary['data_until']})",
            "Cada punto es un distrito (color = peor estado de la ventana). Círculos negros: "
            "distritos con clientes; el tamaño es el gasto de provisiones esperado.",
        )
    )

    windows_data = summary["windows"]
    months = [w["meses"] for w in windows_data]
    fig, axes = plt.subplots(1, 2, figsize=(13, 3.8))
    # Reversals (negative expense) stack below zero, additions above it, so no state hides another.
    above = [0.0] * len(months)
    below = [0.0] * len(months)
    for state in [s for s in STATE_COLORS if s != "sin_dato"]:
        values = [w["gasto_por_estado"].get(state, 0.0) / 1000 for w in windows_data]
        base = [b if v < 0 else a for v, a, b in zip(values, above, below, strict=True)]
        axes[0].bar(
            months,
            values,
            bottom=base,
            color=STATE_COLORS[state],
            width=0.6,
            label=STATE_LABELS[state],
            edgecolor="white",
            linewidth=1,
            zorder=2,
        )
        above = [a + max(v, 0.0) for a, v in zip(above, values, strict=True)]
        below = [b + min(v, 0.0) for b, v in zip(below, values, strict=True)]
    axes[0].axhline(0, color=TEXT_2, linewidth=0.8, zorder=3)
    for m, w, top in zip(months, windows_data, above, strict=True):
        axes[0].text(
            m,
            top + max(above) * 0.02,
            f"S/ {w['gasto_provisiones_esperado'] / 1000:,.0f} mil",
            ha="center",
            va="bottom",
            fontsize=8,
            color=TEXT,
        )
    axes[0].set_xticks(months, [f"{m} m" for m in months])
    axes[0].set_ylabel("miles de soles")
    axes[0].set_title("Gasto de provisiones esperado, por estado de la zona")
    axes[0].legend(fontsize=8, loc="upper left")
    affected = [w["clientes_afectados"] for w in windows_data]
    axes[1].bar(months, affected, color=BLUE, width=0.6, zorder=2)
    for m, a, w in zip(months, affected, windows_data, strict=True):
        axes[1].text(
            m, a, f"{a} ({a / max(w['clientes'], 1):.1%})", ha="center", va="bottom", fontsize=8
        )
    axes[1].set_xticks(months, [f"{m} m" for m in months])
    axes[1].set_title("Clientes afectados (P(categoría peor) ≥ 50 %)")
    paths.append(
        _save(
            fig,
            out,
            "pronostico_gasto_y_afectados.png",
            "Pronóstico por ventana: lo que la Caja tendría que provisionar",
            "Gasto = provisión requerida esperada al final de la ventana - provisión constituida "
            "hoy (bajo el cero: reversión neta de esas zonas; arriba, el total neto). "
            "Cartera sintética.",
        )
    )
    return paths


def portfolio_charts(portfolio: Path, out: Path) -> list[Path]:
    plt = _plt()
    snap = pl.read_parquet(portfolio / "snapshot_mensual.parquet")
    clients = pl.read_parquet(portfolio / "clientes.parquet").select(
        "cliente_id", "rubro_actividad"
    )
    rubro = pl.col("rubro_actividad")
    group = (
        pl.when(
            rubro.str.starts_with("cultivo")
            | rubro.str.starts_with("crianza")
            | rubro.str.starts_with("pesca")
        )
        .then(pl.lit("Agro y pesca"))
        .when(rubro.str.starts_with("empleo"))
        .then(pl.lit("Empleo dependiente"))
        .otherwise(pl.lit("Comercio, transporte y servicios"))
    )
    frame = snap.join(clients, on="cliente_id").with_columns(group.alias("grupo"))
    total = (
        frame.group_by("periodo")
        .agg((pl.col("dias_atraso") > 30).mean().alias("mora"))
        .sort("periodo")
    )
    by_group = (
        frame.group_by("periodo", "grupo")
        .agg((pl.col("dias_atraso") > 30).mean().alias("mora"))
        .sort("periodo")
    )
    periods = total["periodo"].to_list()
    x = list(range(len(periods)))
    fig, axes = plt.subplots(2, 1, figsize=(12, 6.4), sharex=True)
    axes[0].plot(x, [100 * v for v in total["mora"].to_list()], color=BLUE, linewidth=2)
    axes[0].set_title("Créditos con más de 30 días de atraso, % (toda la cartera)")
    for label, period in (("Ciclón Yaku / Niño costero", "2023-03"), ("Lluvias 2025", "2025-03")):
        if period in periods:
            i = periods.index(period)
            axes[0].axvline(i, color=TEXT_2, linewidth=0.8, linestyle="--")
            axes[0].text(
                i - 0.6,
                axes[0].get_ylim()[1],
                label,
                fontsize=8,
                color=TEXT_2,
                va="top",
                ha="right",
            )
    colors = {
        "Agro y pesca": ORANGE,
        "Comercio, transporte y servicios": BLUE,
        "Empleo dependiente": AQUA,
    }
    for name, color in colors.items():
        part = by_group.filter(pl.col("grupo") == name)
        idx = [periods.index(p) for p in part["periodo"].to_list()]
        values = [100 * v for v in part["mora"].to_list()]
        axes[1].plot(idx, values, color=color, linewidth=2, label=name)
    axes[1].set_title("Por tipo de cliente")
    axes[1].legend(fontsize=8, loc="upper left")
    ticks = [i for i, p in enumerate(periods) if p.endswith("-01")]
    axes[1].set_xticks(ticks, [periods[i][:4] for i in ticks])
    axes[1].set_xlim(0, len(periods))
    return [
        _save(
            fig,
            out,
            "cartera_mora_mensual.png",
            "Cartera sintética: la mora sube cuando llueve fuerte (eventos reales de INDECI)",
            "Clientes inventados; los meses y distritos de las emergencias son reales. El agro y "
            "la pesca sufren más; el empleo público casi no se mueve.",
        )
    ]


# --- CLI ---------------------------------------------------------------------------------------


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gráficos de los modelos y del pronóstico")
    parser.add_argument("--modelos-atraso", type=Path, default=DEFAULT_ARREARS_MODELS)
    parser.add_argument("--modelos-clima", type=Path, default=DEFAULT_FORECAST_MODELS)
    parser.add_argument("--predicciones", type=Path, default=DEFAULT_PREDICTIONS)
    parser.add_argument("--carteras", type=Path, default=DEFAULT_PORTFOLIOS)
    parser.add_argument("--salida", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    args.salida.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    arrears = args.modelos_atraso / "arrears_model.json"
    if arrears.is_file():
        paths += arrears_charts(json.loads(arrears.read_text(encoding="utf-8")), args.salida)
    climate = sorted(args.modelos_clima.glob("h*.json"), key=lambda p: int(p.stem[1:] or 0))
    paths += climate_charts(
        [json.loads(p.read_text(encoding="utf-8")) for p in climate], args.salida
    )
    runs = sorted(p for p in args.predicciones.glob("*") if (p / "resumen.json").is_file())
    if runs:
        paths += forecast_charts(runs[-1], args.salida)
    if args.carteras.is_dir() and any(args.carteras.glob("*/snapshot_mensual.parquet")):
        paths += portfolio_charts(latest_portfolio(args.carteras), args.salida)
    if not paths:
        print("No hay modelos ni pronósticos todavía: entrena y pronostica primero.")
        return 1
    for path in paths:
        print(f"Escrito: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
