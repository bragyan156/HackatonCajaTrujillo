"""Reads back what the worker stored: the provision forecast (parquet) and the model reports."""

import csv
import json
import threading
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import polars as pl

from core.modules.credit_risk.domain.entities import (
    CreditForecast,
    ProvisionForecastRun,
    WindowTotals,
    ZoneForecast,
    ZoneMonth,
)
from core.modules.credit_risk.domain.errors import ForecastNotFoundError, ModelReportNotFoundError
from core.modules.credit_risk.domain.sbs import ARREARS_BUCKETS
from core.modules.credit_risk.infrastructure.adapters.arrears_model import SUMMARY_FILE
from core.modules.credit_risk.infrastructure.adapters.forecast_writer import (
    CREDITS_FILE,
    ZONE_MONTHS_FILE,
    ZONES_FILE,
)
from core.modules.credit_risk.infrastructure.adapters.forecast_writer import (
    SUMMARY_FILE as FORECAST_SUMMARY_FILE,
)

TRAMO_PREFIX = "prob_tramo_"


def latest_forecast_dir(root: Path) -> Path | None:
    """The most recent ``<root>/<YYYY-MM>/`` holding a complete forecast."""
    runs = sorted(
        p
        for p in root.glob("*")
        if (p / FORECAST_SUMMARY_FILE).is_file()
        and all((p / f).is_file() for f in (ZONES_FILE, ZONE_MONTHS_FILE, CREDITS_FILE))
    )
    return runs[-1] if runs else None


def read_forecast(directory: Path) -> ProvisionForecastRun:
    summary = json.loads((directory / FORECAST_SUMMARY_FILE).read_text(encoding="utf-8"))
    tramo_columns = [f"{TRAMO_PREFIX}{b.label}" for b in ARREARS_BUCKETS]
    credits = []
    for row in pl.read_parquet(directory / CREDITS_FILE).iter_rows(named=True):
        row["prob_tramos"] = [float(row.pop(c)) for c in tramo_columns]
        credits.append(row)
    return build_forecast_run(
        summary,
        zones=pl.read_parquet(directory / ZONES_FILE).iter_rows(named=True),
        months=pl.read_parquet(directory / ZONE_MONTHS_FILE).iter_rows(named=True),
        credits=credits,
        output_dir=str(directory),
        files=tuple(str(directory / f) for f in (ZONES_FILE, ZONE_MONTHS_FILE, CREDITS_FILE)),
    )


def build_forecast_run(
    summary: Mapping[str, Any],
    *,
    zones: Iterable[Mapping[str, Any]],
    months: Iterable[Mapping[str, Any]],
    credits: Iterable[Mapping[str, Any]],
    output_dir: str = "",
    files: tuple[str, ...] = (),
) -> ProvisionForecastRun:
    """A run from rows named like the stored files (credits carry ``prob_tramos`` as a list
    in bucket order), whatever their source. ``summary`` is ``resumen.json``."""
    return ProvisionForecastRun(
        data_until=str(summary["data_until"]),
        generated_at=str(summary["generated_at"]),
        max_months=int(summary["max_months"]),
        zone_months=tuple(ZoneMonth(**row) for row in months),
        zones=tuple(ZoneForecast(**row) for row in zones),
        credits=tuple(
            CreditForecast(
                **{k: v for k, v in row.items() if k != "prob_tramos"},
                prob_tramos=tuple(float(p) for p in row["prob_tramos"]),
            )
            for row in credits
        ),
        totals=tuple(WindowTotals(**w) for w in summary["windows"]),
        output_dir=output_dir,
        files=files,
    )


class ParquetForecastReader:
    """``ForecastReaderPort`` over ``<root>/<YYYY-MM>/``. Keeps the last run in memory and reads
    it again only when the worker writes a newer one."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._lock = threading.Lock()
        self._key: tuple[str, float] | None = None
        self._run: ProvisionForecastRun | None = None

    def latest(self) -> ProvisionForecastRun:
        directory = latest_forecast_dir(self._root)
        if directory is None:
            raise ForecastNotFoundError(str(self._root))
        key = (str(directory), (directory / FORECAST_SUMMARY_FILE).stat().st_mtime)
        with self._lock:
            if self._run is None or self._key != key:
                self._run = read_forecast(directory)
                self._key = key
            return self._run


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class JsonModelReports:
    """``ModelReportPort``: the JSON reports saved next to each model.

    ``atraso``: the arrears model (metrics, model comparison, importances, climate effect by
    activity). ``clima``: one entry per horizon of the climate forecast, with its candidate
    ranking and SHAP top 15 when the experiment folder is still there.
    """

    def __init__(self, arrears_models: Path, forecast_models: Path) -> None:
        self._arrears = arrears_models
        self._forecast = forecast_models

    def reports(self) -> dict[str, Any]:
        out: dict[str, Any] = {"atraso": None, "clima": []}
        arrears = self._arrears / SUMMARY_FILE
        if arrears.is_file():
            out["atraso"] = json.loads(arrears.read_text(encoding="utf-8"))
        for path in sorted(self._forecast.glob("h*.json"), key=lambda p: int(p.stem[1:] or 0)):
            report = json.loads(path.read_text(encoding="utf-8"))
            experiment = report.get("experiment_dir")
            if experiment:
                folder = Path(str(experiment).replace("\\", "/"))
                if not folder.is_absolute():
                    folder = self._forecast.parent.parent.parent / folder
                report["shap_top15"] = _read_csv(folder / "shap_top15.csv")
                report["comparacion"] = _read_csv(folder / "results.csv")
            out["clima"].append(report)
        if out["atraso"] is None and not out["clima"]:
            raise ModelReportNotFoundError(f"{self._arrears} y {self._forecast}")
        return out
