"""Polars transforms that turn the cleaned sources into district x month features.

Every history feature only looks at months strictly before the current one.
"""

import math
from collections.abc import Iterable

import polars as pl

from core.modules.risk_dataset.domain.rules import (
    CLIMATOLOGY_YEARS,
    NINO_ICEN_THRESHOLD,
    RAIN_HAZARDS,
    TARGET_COLUMN,
    split_for_year,
)

_REGIONS = {
    "COSTA": "region_costa",
    "SIERRA": "region_sierra",
    "SELVA ALTA": "region_selva_alta",
    "SELVA BAJA": "region_selva_baja",
}


def panel(ubigeos: Iterable[str], first_year: int, last_year: int) -> pl.DataFrame:
    """Every district x every month of the window."""
    districts = pl.DataFrame({"ubigeo": sorted(set(ubigeos))}, schema={"ubigeo": pl.Utf8})
    months = pl.DataFrame(
        {
            "anio": [y for y in range(first_year, last_year + 1) for _ in range(12)],
            "mes": [m for _ in range(first_year, last_year + 1) for m in range(1, 13)],
        },
        schema={"anio": pl.Int32, "mes": pl.Int32},
    )
    return districts.join(months, how="cross")


def monthly_target(emergencies: pl.DataFrame) -> pl.DataFrame:
    """ubigeo, anio, mes -> 1 for months with at least one rain-driven emergency."""
    return (
        emergencies.filter(pl.col("peligro").is_in(sorted(RAIN_HAZARDS)))
        .select("ubigeo", "anio", "mes")
        .unique()
        .with_columns(pl.lit(1, dtype=pl.Int8).alias(TARGET_COLUMN))
    )


def add_target_and_history(base: pl.DataFrame, target: pl.DataFrame) -> pl.DataFrame:
    frame = (
        base.join(target, on=["ubigeo", "anio", "mes"], how="left")
        .with_columns(pl.col(TARGET_COLUMN).fill_null(0).cast(pl.Int8))
        .sort("ubigeo", "anio", "mes")
    )
    y = pl.col(TARGET_COLUMN).cast(pl.Float64)
    prev = y.shift(1).over("ubigeo")
    return (
        frame.with_columns(
            prev.fill_null(0).alias("emerg_lag1"),
            prev.rolling_sum(window_size=12, min_samples=1)
            .over("ubigeo")
            .fill_null(0)
            .alias("emerg_prev_12m"),
            (y.cum_sum().over("ubigeo") - y).alias("_past_total"),
            pl.int_range(pl.len()).over("ubigeo").alias("_past_months"),
            (y.cum_sum().over("ubigeo", "mes") - y).alias("emerg_mismo_mes_hist"),
        )
        .with_columns(
            pl.when(pl.col("_past_months") > 0)
            .then(pl.col("_past_total") / pl.col("_past_months"))
            .otherwise(0.0)
            .alias("emerg_hist_tasa")
        )
        .drop("_past_total", "_past_months")
    )


def rain_features(rain: pl.DataFrame) -> pl.DataFrame:
    """From the long 1981+ rainfall table: lags, 3-month sums and anomalies."""
    first, last = CLIMATOLOGY_YEARS
    climatology = (
        rain.filter(pl.col("anio").is_between(first, last))
        .group_by("ubigeo", "mes")
        .agg(pl.col("lluvia_mm").mean().alias("lluvia_clim_mm"))
    )
    annual = climatology.group_by("ubigeo").agg(
        pl.col("lluvia_clim_mm").sum().alias("lluvia_anual_clim_mm")
    )
    lluvia = pl.col("lluvia_mm")
    return (
        rain.sort("ubigeo", "anio", "mes")
        .with_columns(
            lluvia.shift(1).over("ubigeo").alias("lluvia_lag1_mm"),
            lluvia.rolling_sum(window_size=3, min_samples=3).over("ubigeo").alias("lluvia_3m_mm"),
        )
        .join(climatology, on=["ubigeo", "mes"], how="left")
        .join(annual, on="ubigeo", how="left")
        .with_columns(
            (lluvia - pl.col("lluvia_clim_mm")).alias("lluvia_anom_mm"),
            (lluvia / (pl.col("lluvia_clim_mm") + 1.0)).alias("lluvia_ratio_clim"),
        )
    )


def enso_features(icen: pl.DataFrame) -> pl.DataFrame:
    value = pl.col("icen")
    return icen.sort("anio", "mes").with_columns(
        value.shift(1).alias("icen_lag1"),
        value.shift(2).alias("icen_lag2"),
        value.rolling_mean(window_size=3, min_samples=3).alias("icen_3m"),
        (value >= NINO_ICEN_THRESHOLD).cast(pl.Int8).alias("nino_costero"),
    )


def region_features(emergencies: pl.DataFrame) -> pl.DataFrame:
    """Natural region of each district (the one INDECI records most often), one-hot."""
    mode = (
        emergencies.drop_nulls("region")
        .group_by("ubigeo", "region")
        .len()
        .sort("ubigeo", "len", "region", descending=[False, True, False])
        .unique("ubigeo", keep="first")
    )
    return mode.select(
        "ubigeo",
        *[(pl.col("region") == name).cast(pl.Int8).alias(col) for name, col in _REGIONS.items()],
    )


def calendar_features(frame: pl.DataFrame) -> pl.DataFrame:
    angle = 2 * math.pi * (pl.col("mes") - 1) / 12
    years = frame.get_column("anio").unique().to_list()
    splits = {year: split_for_year(year) for year in years}
    return frame.with_columns(
        angle.sin().alias("mes_sin"),
        angle.cos().alias("mes_cos"),
        pl.format("{}-{}", pl.col("anio"), pl.col("mes").cast(pl.Utf8).str.zfill(2)).alias(
            "periodo"
        ),
        pl.col("anio").replace_strict(splits, return_dtype=pl.Utf8).alias("split"),
    )
