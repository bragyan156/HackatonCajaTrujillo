"""``PortfolioReaderPort`` over the files on disk.

- The synthetic portfolio (``<portfolio_root>/<fecha>/``): clientes, asesores, snapshot_mensual.
- The provision forecast the worker stores (``<forecast_root>/<YYYY-MM>/``), written by
  ``credit_risk.ParquetForecastWriter``: one row per credit x window, district x window and
  district x month.
"""

import json
import threading
from pathlib import Path

import polars as pl

from core.modules.portfolio.domain.entities import (
    CLIENT_WINDOW,
    Advisor,
    Client,
    DistrictMonth,
    DistrictOutlook,
    PortfolioData,
    TrendRow,
)
from core.modules.portfolio.domain.errors import PortfolioDataNotFoundError

CLIENTS_FILE = "clientes.parquet"
ADVISORS_FILE = "asesores.parquet"
SNAPSHOT_FILE = "snapshot_mensual.parquet"
FORECAST_CREDITS_FILE = "pronostico_credito.parquet"
FORECAST_ZONES_FILE = "pronostico_zona.parquet"
FORECAST_MONTHS_FILE = "pronostico_zona_mes.parquet"
FORECAST_SUMMARY_FILE = "resumen.json"

# SBS categories, best to worst: a client shows its worst credit.
CATEGORY_ORDER = ("Normal", "CPP", "Deficiente", "Dudoso", "Pérdida")


def _latest(root: Path, files: tuple[str, ...]) -> Path | None:
    runs = sorted(p for p in root.glob("*") if all((p / f).is_file() for f in files))
    return runs[-1] if runs else None


def _worst(column: str) -> pl.Expr:
    rank = pl.col(column).replace_strict(
        {c: i for i, c in enumerate(CATEGORY_ORDER)}, default=0, return_dtype=pl.Int32
    )
    return pl.col(column).sort_by(rank).last()


def read_portfolio(portfolio_dir: Path, forecast_dir: Path) -> PortfolioData:
    summary = json.loads((forecast_dir / FORECAST_SUMMARY_FILE).read_text(encoding="utf-8"))
    data_until = str(summary["data_until"])

    clientes = pl.read_parquet(portfolio_dir / CLIENTS_FILE)
    snapshot = pl.read_parquet(portfolio_dir / SNAPSHOT_FILE)
    cuotas = (
        snapshot.filter(pl.col("periodo") == data_until)
        .group_by("cliente_id")
        .agg(pl.col("cuota_mensual").sum())
    )
    trend = (
        snapshot.filter(pl.col("saldo_capital") > 0)
        .join(clientes.select("cliente_id", "agencia_id", "asesor_id"), on="cliente_id")
        .group_by("periodo", "agencia_id", "asesor_id")
        .agg(
            pl.len().alias("creditos"),
            pl.col("saldo_capital").sum(),
            pl.col("saldo_capital")
            .filter(pl.col("dias_atraso") > 0)
            .sum()
            .alias("saldo_con_atraso"),
            pl.col("provision_constituida").sum(),
        )
    )
    return build_portfolio(
        data_until=data_until,
        generated_at=str(summary["generated_at"]),
        max_months=int(summary["max_months"]),
        clientes=clientes,
        asesores=pl.read_parquet(portfolio_dir / ADVISORS_FILE),
        cuotas=cuotas,
        credits=pl.read_parquet(forecast_dir / FORECAST_CREDITS_FILE).filter(
            pl.col("meses") == CLIENT_WINDOW
        ),
        trend=trend,
        zones=pl.read_parquet(forecast_dir / FORECAST_ZONES_FILE),
        months=pl.read_parquet(forecast_dir / FORECAST_MONTHS_FILE),
    )


def build_portfolio(
    *,
    data_until: str,
    generated_at: str,
    max_months: int,
    clientes: pl.DataFrame,
    asesores: pl.DataFrame,
    cuotas: pl.DataFrame,
    credits: pl.DataFrame,
    trend: pl.DataFrame,
    zones: pl.DataFrame,
    months: pl.DataFrame,
) -> PortfolioData:
    """``PortfolioData`` from frames with the column names of the parquet files, whatever
    their source. ``credits`` holds only the ``CLIENT_WINDOW`` rows of the forecast;
    ``cuotas`` (cliente_id, cuota_mensual) is the last month; ``trend`` is already grouped
    by periodo, agencia_id and asesor_id."""
    per_client = credits.group_by("cliente_id").agg(
        pl.len().alias("creditos"),
        pl.col("tipo_credito").unique().sort().str.join(", "),
        pl.col("saldo_capital").sum(),
        pl.col("dias_atraso_actual").max().alias("dias_atraso"),
        _worst("categoria_actual").alias("categoria"),
        _worst("categoria_esperada"),
        pl.col("dias_atraso_esperados").max(),
        pl.col("prob_deterioro").max(),
        pl.col("estado_climatico").first(),
        pl.col("prob_clima_max").first().alias("prob_clima"),
        pl.col("afectado").any(),
        pl.col("provision_constituida").sum(),
        pl.col("provision_requerida_esperada").sum(),
        pl.col("gasto_provisiones_esperado").sum(),
        pl.col("ubigeo").first(),
        pl.col("departamento").first(),
        pl.col("provincia").first(),
        pl.col("distrito").first(),
    )
    frame = (
        per_client.join(
            clientes.select(
                "cliente_id",
                pl.col("nombre_cliente").alias("nombre"),
                pl.col("rubro_actividad").alias("rubro"),
                "tipo_persona",
                "tipo_local",
                "agencia_id",
                "asesor_id",
                "latitud",
                "longitud",
            ),
            on="cliente_id",
        )
        .join(cuotas, on="cliente_id", how="left")
        .with_columns(pl.col("cuota_mensual").fill_null(0.0))
        .sort("cliente_id")
    )
    clients = tuple(
        Client(
            **{k: v for k, v in row.items() if k != "tipo_credito"},
            tipo_credito=row["tipo_credito"],
        )
        for row in frame.iter_rows(named=True)
    )
    trend_rows = tuple(
        TrendRow(**row)
        for row in trend.select(
            "periodo",
            "agencia_id",
            "asesor_id",
            "creditos",
            "saldo_capital",
            "saldo_con_atraso",
            "provision_constituida",
        ).iter_rows(named=True)
    )
    outlooks = tuple(
        DistrictOutlook(**row)
        for row in zones.select(
            "meses",
            "ubigeo",
            "departamento",
            "provincia",
            "distrito",
            "latitud",
            "longitud",
            "prob_max",
            "mes_pico",
            "estado",
        ).iter_rows(named=True)
    )
    district_months = tuple(
        DistrictMonth(**row)
        for row in months.select(
            "ubigeo", "periodo", "horizonte", "probabilidad", "estado"
        ).iter_rows(named=True)
    )
    advisors = tuple(
        Advisor(
            asesor_id=row["asesor_id"],
            agencia_id=row["agencia_id"],
            nombre=row["nombre_asesor"],
            user_id=row.get("user_id"),
        )
        for row in asesores.iter_rows(named=True)
    )
    return PortfolioData(
        data_until=data_until,
        generated_at=generated_at,
        max_months=max_months,
        clients=clients,
        advisors=advisors,
        trend=trend_rows,
        outlooks=outlooks,
        months=district_months,
    )


class ParquetPortfolioReader:
    """Keeps the last load in memory and reads again only when a newer portfolio or forecast
    appears (the worker writes new folders; it never edits a stored one)."""

    def __init__(self, portfolio_root: Path, forecast_root: Path) -> None:
        self._portfolio_root = portfolio_root
        self._forecast_root = forecast_root
        self._lock = threading.Lock()
        self._key: tuple[str, str] | None = None
        self._data: PortfolioData | None = None

    def load(self) -> PortfolioData:
        portfolio = _latest(self._portfolio_root, (CLIENTS_FILE, ADVISORS_FILE, SNAPSHOT_FILE))
        forecast = _latest(
            self._forecast_root,
            (
                FORECAST_SUMMARY_FILE,
                FORECAST_CREDITS_FILE,
                FORECAST_ZONES_FILE,
                FORECAST_MONTHS_FILE,
            ),
        )
        if portfolio is None or forecast is None:
            missing = self._portfolio_root if portfolio is None else self._forecast_root
            raise PortfolioDataNotFoundError(str(missing))
        key = (str(portfolio), str(forecast))
        with self._lock:
            if self._data is None or self._key != key:
                self._data = read_portfolio(portfolio, forecast)
                self._key = key
            return self._data
