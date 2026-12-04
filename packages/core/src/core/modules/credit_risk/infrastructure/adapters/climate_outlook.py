"""Rain-emergency forecast per district, read from the saved forecast models (one per horizon).

``history`` gives, for past months ``t``, the probability the forecast issued at ``t`` gave to
``t + h`` (h = 1..6): exactly what a credit officer would have seen at ``t``. ``outlook`` gives
the same for the last data month, i.e. the real forecast of the coming months.
"""

from pathlib import Path

import numpy as np
import polars as pl

from core.modules.credit_risk.domain.climate import HorizonRule
from core.modules.credit_risk.domain.entities import District
from core.modules.credit_risk.domain.errors import CreditRiskError
from core.modules.risk_model import (
    FORECAST_FEATURES,
    JoblibForecastModelStore,
    forecast_frame,
)
from core.modules.risk_model.domain.forecast import add_months

ISSUE = "periodo_emision"
HORIZON = "horizonte"
PROBABILITY = "prob"


def period_index(column: str) -> pl.Expr:
    """'YYYY-MM' -> months since year 0 (for month arithmetic inside polars)."""
    return (
        pl.col(column).str.slice(0, 4).cast(pl.Int64) * 12
        + pl.col(column).str.slice(5, 2).cast(pl.Int64)
        - 1
    )


def index_to_period(expr: pl.Expr) -> pl.Expr:
    year = (expr // 12).cast(pl.String)
    month = (expr % 12 + 1).cast(pl.String).str.zfill(2)
    return pl.concat_str([year, pl.lit("-"), month])


class ClimateOutlook:
    def __init__(self, dataset_path: Path, models_root: Path) -> None:
        self._path = dataset_path
        self._store = JoblibForecastModelStore(models_root)
        self._panel: pl.DataFrame | None = None

    def panel(self) -> pl.DataFrame:
        if self._panel is None:
            if not self._path.is_file():
                raise CreditRiskError(f"no existe el dataset de clima {self._path}")
            self._panel = pl.read_parquet(self._path)
        return self._panel

    def last_period(self) -> str:
        return str(self.panel()["periodo"].max())

    def _model(self, horizon: int):  # type: ignore[no-untyped-def]
        model = self._store.load(horizon)
        if tuple(model.features) != FORECAST_FEATURES:
            raise CreditRiskError(
                f"el modelo de clima a {horizon} meses usa otras variables; vuelve a entrenarlo"
            )
        return model

    def rules(self, months: int) -> tuple[HorizonRule, ...]:
        out = []
        for h in range(1, months + 1):
            model = self._model(h)
            out.append(HorizonRule(h, float(model.alert_threshold), float(model.base_rate)))
        return tuple(out)

    def districts(self) -> list[District]:
        last = self.panel().filter(pl.col("periodo") == self.last_period()).sort("ubigeo")
        return [
            District(
                ubigeo=str(r["ubigeo"]),
                departamento=str(r["departamento"]),
                provincia=str(r["provincia"]),
                distrito=str(r["distrito"]),
                latitud=float(r["latitud"]),
                longitud=float(r["longitud"]),
            )
            for r in last.select(
                "ubigeo", "departamento", "provincia", "distrito", "latitud", "longitud"
            ).to_dicts()
        ]

    def observed(self, ubigeos: list[str], first: str) -> pl.DataFrame:
        """(ubigeo, periodo, emergencia_zona, emergencias_zona_6m) from ``first`` on."""
        return (
            self.panel()
            .filter(pl.col("ubigeo").is_in(ubigeos))
            .select("ubigeo", "periodo", "emergencia_lluvias")
            .sort("ubigeo", "periodo")
            .with_columns(
                pl.col("emergencia_lluvias").fill_null(0).cast(pl.Float64).alias("emergencia_zona")
            )
            .with_columns(
                pl.col("emergencia_zona")
                .rolling_sum(6, min_samples=1)
                .over("ubigeo")
                .alias("emergencias_zona_6m")
            )
            .filter(pl.col("periodo") >= first)
            .drop("emergencia_lluvias")
        )

    def _predict(
        self, panel: pl.DataFrame, horizon: int, targets: pl.Expr, future: int
    ) -> pl.DataFrame:
        frame = forecast_frame(panel, horizon, future_months=future).filter(targets)
        frame = frame.drop_nulls(subset=list(FORECAST_FEATURES))
        if frame.height == 0:
            return pl.DataFrame(
                schema={
                    "ubigeo": pl.String,
                    ISSUE: pl.String,
                    HORIZON: pl.Int64,
                    PROBABILITY: pl.Float64,
                }
            )
        x = frame.select(FORECAST_FEATURES).cast(pl.Float64).to_numpy()
        prob = np.asarray(self._model(horizon).probability(x), dtype=np.float64)
        return frame.select(
            "ubigeo",
            index_to_period(period_index("periodo") - horizon).alias(ISSUE),
            pl.lit(horizon, dtype=pl.Int64).alias(HORIZON),
            pl.Series(PROBABILITY, prob),
        )

    def history(self, ubigeos: list[str], first_issue: str, max_horizon: int) -> pl.DataFrame:
        """(ubigeo, periodo_emision, horizonte, prob) for issue months >= ``first_issue`` whose
        target month is known (<= last data month)."""
        panel = self.panel().filter(pl.col("ubigeo").is_in(ubigeos))
        frames = []
        for h in range(1, max_horizon + 1):
            first_target = add_months(first_issue, h)
            frames.append(self._predict(panel, h, pl.col("periodo") >= first_target, future=0))
        return pl.concat(frames)

    def outlook(self, months: int) -> pl.DataFrame:
        """Forecast issued at the last data month for the next 1..``months`` months, every
        district: (ubigeo, periodo_emision, horizonte, prob)."""
        last = self.last_period()
        frames = []
        for h in range(1, months + 1):
            target = add_months(last, h)
            frames.append(self._predict(self.panel(), h, pl.col("periodo") == target, future=h))
        return pl.concat(frames)
