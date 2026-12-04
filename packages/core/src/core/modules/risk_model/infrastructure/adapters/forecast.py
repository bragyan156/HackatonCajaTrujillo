"""Forecast features from the district x month panel, plus future rows to predict.

For target month ``t`` and horizon ``h`` every observed value comes from month ``t - h`` or
earlier (the ICEN from ``t - h - 2``), so training rows see exactly what a real forecast would.
"""

from pathlib import Path

import numpy as np
import polars as pl

from core.modules.risk_model.domain.entities import (
    PERIOD_COLUMN,
    SPLIT_COLUMN,
    SPLITS,
    TARGET_COLUMN,
    ExperimentData,
)
from core.modules.risk_model.domain.errors import DatasetNotFoundError, InvalidExperimentDataError
from core.modules.risk_model.domain.forecast import (
    FORECAST_FEATURES,
    STATIC_FEATURES,
    UnknownDistrictError,
    add_months,
)
from core.modules.risk_model.infrastructure.adapters.data import frame_to_split

ID_COLUMNS: tuple[str, ...] = ("ubigeo", "departamento", "provincia", "distrito")
FUTURE_SPLIT = "futuro"
NINO_THRESHOLD = 0.4


def read_panel(dataset_path: Path) -> pl.DataFrame:
    if not dataset_path.is_file():
        raise DatasetNotFoundError(str(dataset_path))
    return pl.read_parquet(dataset_path)


def add_future_rows(panel: pl.DataFrame, months: int) -> pl.DataFrame:
    """Append ``months`` empty months after the last period for every district.

    Calendar, rain normal and district attributes are filled (they are known in advance);
    rain, ICEN and the target stay null.
    """
    if months <= 0:
        return panel
    last = str(panel[PERIOD_COLUMN].max())
    periods = pl.DataFrame({PERIOD_COLUMN: [add_months(last, k) for k in range(1, months + 1)]})
    periods = periods.with_columns(
        pl.col(PERIOD_COLUMN).str.slice(5, 2).cast(pl.Int64).cast(pl.Float64).alias("mes")
    )
    calendar = panel.select("mes", "mes_sin", "mes_cos").unique(subset="mes")
    normals = panel.select("ubigeo", "mes", "lluvia_clim_mm").unique(subset=["ubigeo", "mes"])
    districts = panel.filter(pl.col(PERIOD_COLUMN) == last).select(
        *ID_COLUMNS, "lluvia_anual_clim_mm", *STATIC_FEATURES
    )
    future = (
        districts.join(periods, how="cross")
        .join(calendar, on="mes", how="left")
        .join(normals, on=["ubigeo", "mes"], how="left")
        .with_columns(pl.lit(FUTURE_SPLIT).alias(SPLIT_COLUMN))
    )
    return pl.concat([panel, future], how="diagonal_relaxed")


def forecast_frame(panel: pl.DataFrame, horizon: int, future_months: int = 0) -> pl.DataFrame:
    """One row per district and month with the forecast features for ``horizon``."""
    if horizon < 1:
        raise ValueError("el horizonte debe ser >= 1")
    frame = add_future_rows(panel, future_months).sort("ubigeo", PERIOD_COLUMN)
    target = pl.col(TARGET_COLUMN).cast(pl.Float64)
    known = target.shift(horizon)
    by_district = "ubigeo"
    frame = frame.with_columns(
        pl.col("lluvia_mm").shift(horizon).over(by_district).alias("ult_lluvia_mm"),
        pl.col("lluvia_3m_mm").shift(horizon).over(by_district).alias("ult_lluvia_3m_mm"),
        pl.col("lluvia_anom_mm").shift(horizon).over(by_district).alias("ult_lluvia_anom_mm"),
        pl.col("lluvia_ratio_clim").shift(horizon).over(by_district).alias("ult_lluvia_ratio_clim"),
        # icen_lag2 of row t - h is the ICEN of t - h - 2, the last one published by then
        pl.col("icen_lag2").shift(horizon).over(by_district).alias("ult_icen"),
        pl.col("icen_lag2").shift(horizon + 1).over(by_district).alias("ult_icen_previo"),
        known.over(by_district).alias("ult_emergencia"),
        known.rolling_sum(12, min_samples=1).over(by_district).alias("emerg_prev_12m_conocido"),
        (known.cum_sum() / known.cum_count()).over(by_district).alias("emerg_hist_tasa_conocida"),
        # same calendar month of earlier years: always older than t - h for h <= 12
        target.shift(1)
        .cum_sum()
        .over(["ubigeo", "mes"])
        .fill_null(0.0)
        .alias("emerg_mismo_mes_hist"),
    ).with_columns(
        (pl.col("ult_icen") >= NINO_THRESHOLD).cast(pl.Float64).alias("ult_nino_costero")
    )
    return frame


def _complete(frame: pl.DataFrame) -> pl.DataFrame:
    """Rows whose forecast features are all known (drops the first months of the series)."""
    return frame.drop_nulls(subset=list(FORECAST_FEATURES))


class ParquetForecastData:
    """Training data for one horizon: forecast features, split by the target month's year."""

    def __init__(self, horizon: int) -> None:
        self._horizon = horizon

    def load(self, dataset_path: str) -> ExperimentData:
        frame = _complete(forecast_frame(read_panel(Path(dataset_path)), self._horizon))
        missing = [c for c in (TARGET_COLUMN, SPLIT_COLUMN) if c not in frame.columns]
        if missing:
            raise InvalidExperimentDataError(f"faltan columnas en el dataset: {missing}")
        splits = {
            name: frame_to_split(
                name, frame.filter(pl.col(SPLIT_COLUMN) == name), FORECAST_FEATURES
            )
            for name in SPLITS
        }
        if any(s.rows == 0 for s in splits.values()):
            raise InvalidExperimentDataError("alguna partición quedó vacía")
        return ExperimentData(
            dataset_path=dataset_path,
            features=FORECAST_FEATURES,
            train=splits["train"],
            valid=splits["valid"],
            test=splits["test"],
        )


class ParquetForecastFeatures:
    """Builds the feature rows of a future month from the latest risk dataset."""

    def __init__(self, dataset_path: Path) -> None:
        self._path = dataset_path
        self._panel: pl.DataFrame | None = None

    def _data(self) -> pl.DataFrame:
        if self._panel is None:
            self._panel = read_panel(self._path)
        return self._panel

    def last_period(self) -> str:
        return str(self._data()[PERIOD_COLUMN].max())

    def rows(
        self, target_period: str, horizon: int, ubigeos: list[str] | None = None
    ) -> tuple[list[dict[str, str]], np.ndarray]:
        panel = self._data()
        last = self.last_period()
        future = horizon if target_period > last else 0
        frame = forecast_frame(panel, horizon, future_months=future)
        rows = frame.filter(pl.col(PERIOD_COLUMN) == target_period)
        if ubigeos is not None:
            wanted = [u.strip().zfill(6) for u in ubigeos]
            missing = sorted(set(wanted) - set(rows["ubigeo"].to_list()))
            if missing:
                raise UnknownDistrictError(missing)
            rows = rows.filter(pl.col("ubigeo").is_in(wanted))
        rows = _complete(rows)
        ids = rows.select(*ID_COLUMNS).to_dicts()
        x = rows.select(FORECAST_FEATURES).cast(pl.Float64).to_numpy()
        return [{k: str(v) for k, v in row.items()} for row in ids], x
