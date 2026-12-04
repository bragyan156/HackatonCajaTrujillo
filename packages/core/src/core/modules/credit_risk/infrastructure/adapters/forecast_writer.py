"""Writes a provision forecast as parquet tables (what the API and the map will read)."""

import json
from dataclasses import asdict, fields
from pathlib import Path

import polars as pl

from core.modules.credit_risk.domain.entities import (
    CreditForecast,
    ProvisionForecastRun,
    ZoneForecast,
    ZoneMonth,
)
from core.modules.credit_risk.domain.sbs import ARREARS_BUCKETS

ZONES_FILE = "pronostico_zona.parquet"
ZONE_MONTHS_FILE = "pronostico_zona_mes.parquet"
CREDITS_FILE = "pronostico_credito.parquet"
SUMMARY_FILE = "resumen.json"


def _frame(rows: tuple[object, ...], kind: type) -> pl.DataFrame:
    if rows:
        return pl.DataFrame([asdict(r) for r in rows])  # type: ignore[call-overload]
    return pl.DataFrame(schema=[f.name for f in fields(kind)])


def zones_frame(run: ProvisionForecastRun) -> pl.DataFrame:
    return _frame(run.zones, ZoneForecast)


def credits_frame(run: ProvisionForecastRun) -> pl.DataFrame:
    frame = _frame(run.credits, CreditForecast)
    if frame.height == 0:
        return frame
    probs = frame["prob_tramos"].to_list()
    return frame.drop("prob_tramos").with_columns(
        pl.Series(f"prob_tramo_{b.label}", [p[b.index] for p in probs]) for b in ARREARS_BUCKETS
    )


class ParquetForecastWriter:
    def write(self, run: ProvisionForecastRun, output_dir: str) -> list[str]:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        tables = {
            ZONES_FILE: zones_frame(run),
            ZONE_MONTHS_FILE: _frame(run.zone_months, ZoneMonth),
            CREDITS_FILE: credits_frame(run),
        }
        paths = []
        for name, frame in tables.items():
            path = out / name
            frame.write_parquet(path)
            paths.append(str(path))
        summary = {
            "data_until": run.data_until,
            "generated_at": run.generated_at,
            "max_months": run.max_months,
            "windows": [asdict(t) for t in run.totals],
            "files": {name: str(out / name) for name in tables},
            "notes": [
                "Ventana de N meses: desde el mes siguiente al último dato hasta N meses después.",
                "gasto_provisiones_esperado = provisión requerida esperada al final de la "
                "ventana - provisión constituida hoy (no se suma mes a mes).",
                "Saldo y garantías como hoy: el gasto mide solo el cambio de categoría.",
                "Cartera sintética: los clientes y créditos son inventados.",
            ],
        }
        path = out / SUMMARY_FILE
        path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        paths.append(str(path))
        return paths
