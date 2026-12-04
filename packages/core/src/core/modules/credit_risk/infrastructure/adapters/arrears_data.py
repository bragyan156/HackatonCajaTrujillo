"""Rows of the arrears model, built with polars from the portfolio files and the climate forecast.

One base row per credit and month ``t`` (what the Caja knows at the close of ``t``). A training
row adds a horizon ``h`` (1..6), the climate forecast issued at ``t`` for ``t + 1 .. t + h`` and
the target: the arrears bucket of the same credit at ``t + h``.
"""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import polars as pl
from numpy.typing import NDArray

from core.modules.credit_risk.domain.climate import HorizonRule
from core.modules.credit_risk.domain.entities import (
    ArrearsSplit,
    ArrearsTrainingData,
    CreditPosition,
    CurrentPortfolio,
    DistrictOutlook,
)
from core.modules.credit_risk.domain.errors import (
    PortfolioNotFoundError,
    PortfolioOutOfSyncError,
)
from core.modules.credit_risk.domain.features import (
    ARREARS_FEATURES,
    CATEGORICAL_FEATURES,
    MAX_WINDOW,
    OVER_INDEBTED_RATIO,
)
from core.modules.credit_risk.domain.sbs import DEFAULT_POLICY, ProvisionPolicy
from core.modules.credit_risk.infrastructure.adapters.climate_outlook import (
    HORIZON,
    ISSUE,
    PROBABILITY,
    ClimateOutlook,
    period_index,
)
from core.modules.credit_risk.infrastructure.adapters.provisioning import (
    TYPE_INDEX,
    buckets_of,
    provisions_by_bucket,
    rate_table,
)
from core.modules.credit_risk.infrastructure.adapters.synthetic_portfolio import (
    CLIENTS_FILE,
    CREDITS_FILE,
    SNAPSHOT_FILE,
)
from core.modules.risk_model.domain.forecast import add_months

Progress = Callable[[str], None]
SPLIT_COLUMNS = (
    "sk_sin_garantia",
    "sk_gar_preferida",
    "sk_gar_muy_rapida",
    "sk_gar_autoliquidable",
)
PROB_COLUMNS = tuple(f"p{h}" for h in range(1, MAX_WINDOW + 1))


def _quiet(_: str) -> None:
    return None


def read_portfolio(portfolio_dir: str) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    root = Path(portfolio_dir)
    paths = [root / CLIENTS_FILE, root / CREDITS_FILE, root / SNAPSHOT_FILE]
    if not all(p.is_file() for p in paths):
        raise PortfolioNotFoundError(str(root))
    clients, credits, snapshot = (pl.read_parquet(p) for p in paths)
    return clients, credits, snapshot


def base_rows(clients: pl.DataFrame, credits: pl.DataFrame, snapshot: pl.DataFrame) -> pl.DataFrame:
    """One row per credit x month with every feature that does not depend on the horizon."""
    snap = snapshot.with_columns(period_index("periodo").alias("t")).sort("credito_id", "t")
    monthly = (
        snap.group_by("cliente_id", "t")
        .agg(
            pl.col("ingreso_mensual").first(),
            pl.col("deuda_total_sistema").first(),
            pl.col("nuevos_creditos_mes").first(),
        )
        .sort("cliente_id", "t")
        .with_columns(
            pl.col("ingreso_mensual")
            .shift(1)
            .rolling_mean(6, min_samples=1)
            .over("cliente_id")
            .alias("_avg6")
        )
        .with_columns(
            (pl.col("ingreso_mensual") / pl.col("_avg6") - 1).alias("var_ingreso_pct"),
            (
                pl.col("ingreso_mensual").rolling_mean(3, min_samples=1).over("cliente_id")
                / pl.col("_avg6")
                - 1
            ).alias("var_ingreso_3m_pct"),
            (
                pl.col("deuda_total_sistema")
                / pl.col("deuda_total_sistema").shift(6).over("cliente_id")
                - 1
            )
            .clip(-1.0, 5.0)
            .alias("var_deuda_6m_pct"),
            pl.col("nuevos_creditos_mes")
            .rolling_sum(3, min_samples=1)
            .over("cliente_id")
            .alias("creditos_nuevos_3m"),
        )
        .select(
            "cliente_id",
            "t",
            "var_ingreso_pct",
            "var_ingreso_3m_pct",
            "var_deuda_6m_pct",
            "creditos_nuevos_3m",
        )
    )
    delinquent = (pl.col("dias_atraso") > 8).cast(pl.Float64)
    frame = (
        snap.with_columns(
            pl.col("dias_atraso")
            .rolling_max(6, min_samples=1)
            .over("credito_id")
            .alias("dias_atraso_max_6m"),
            delinquent.rolling_sum(12, min_samples=1)
            .over("credito_id")
            .alias("meses_con_atraso_12m"),
            (pl.col("dias_atraso") - pl.col("dias_atraso").shift(1).over("credito_id"))
            .fill_null(0)
            .alias("var_dias_atraso_1m"),
        )
        .join(monthly, on=["cliente_id", "t"], how="left")
        .join(
            credits.select(
                "credito_id",
                "tipo_credito",
                "monto_desembolsado",
                "elegible_planilla",
                "pignoraticio",
            ),
            on="credito_id",
            how="left",
        )
        .join(
            clients.select(
                "cliente_id",
                "nombre_cliente",
                "tipo_persona",
                "fuente_ingreso",
                "rubro_actividad",
                "tipo_local",
                "num_trabajadores",
                "fecha_inicio_actividad",
                "fecha_alta_cliente",
                "ubigeo_negocio",
                "agencia_id",
                "asesor_id",
            ),
            on="cliente_id",
            how="left",
        )
    )
    return frame.with_columns(
        (pl.col("t") - period_index("fecha_inicio_actividad"))
        .clip(0, None)
        .cast(pl.Float64)
        .alias("antiguedad_negocio_meses"),
        (pl.col("t") - period_index("fecha_alta_cliente"))
        .clip(0, None)
        .cast(pl.Float64)
        .alias("antiguedad_cliente_meses"),
        pl.col("saldo_capital").log1p().alias("saldo_capital_log"),
        pl.col("cuota_mensual").log1p().alias("cuota_mensual_log"),
        (1 - pl.col("saldo_capital") / pl.col("monto_desembolsado"))
        .clip(0.0, 1.0)
        .alias("avance_pago"),
        (1 - pl.col("sk_sin_garantia") / pl.col("saldo_capital"))
        .clip(0.0, 1.0)
        .fill_nan(0.0)
        .alias("garantia_cubierta_pct"),
        pl.col("ingreso_mensual").log1p().alias("ingreso_mensual_log"),
        pl.col("deuda_total_sistema").log1p().alias("deuda_total_log"),
        (
            (pl.col("ratio_cuota_ingreso") > OVER_INDEBTED_RATIO)
            | ((pl.col("num_entidades") >= 4) & (pl.col("creditos_nuevos_3m") >= 2))
        )
        .cast(pl.Float64)
        .alias("sobreendeudado"),
        pl.col("dias_atraso")
        .map_batches(lambda s: pl.Series(buckets_of(s.to_numpy().astype(np.int64))))
        .alias("tramo_actual"),
    ).with_columns(
        pl.col(c).fill_null(0.0)
        for c in ("var_ingreso_pct", "var_ingreso_3m_pct", "var_deuda_6m_pct")
    )


def climate_window(
    probs: NDArray[np.float64], horizon: NDArray[np.int64], rules: tuple[HorizonRule, ...]
) -> dict[str, NDArray[np.float64]]:
    """Window features from the forecast issued at ``t``: ``probs[i, k]`` is month ``k + 1``."""
    k = np.arange(probs.shape[1])
    inside = k[None, :] < horizon[:, None]
    p = np.where(inside, probs, np.nan)
    thresholds = np.array([r.alert_threshold for r in rules])[: probs.shape[1]]
    with np.errstate(invalid="ignore"):
        alert = np.where(inside, probs >= thresholds[None, :], False)
    rows = np.arange(probs.shape[0])
    missing = np.isnan(np.where(inside, probs, 0.0)).any(axis=1)
    with np.errstate(invalid="ignore"):
        peak = np.where(inside, p, -np.inf).max(axis=1)
    out = {
        "clima_prob_mes": probs[rows, horizon - 1],
        "clima_prob_max_ventana": peak,
        "clima_prob_alguna_ventana": 1.0 - np.prod(np.where(inside, 1.0 - probs, 1.0), axis=1),
        "clima_meses_alerta_ventana": alert.sum(axis=1).astype(np.float64),
    }
    return {name: np.where(missing, np.nan, values) for name, values in out.items()}


def encode(frame: pl.DataFrame, levels: dict[str, tuple[str, ...]]) -> NDArray[np.float64]:
    """Feature matrix in ``ARREARS_FEATURES`` order; categories as their level index
    (unknown -> NaN, which the model treats as missing)."""
    columns = []
    for name in ARREARS_FEATURES:
        if name in CATEGORICAL_FEATURES:
            lookup = {v: float(i) for i, v in enumerate(levels[name])}
            columns.append(
                np.array([lookup.get(v, np.nan) for v in frame[name].to_list()], dtype=np.float64)
            )
        else:
            columns.append(frame[name].cast(pl.Float64).fill_null(np.nan).to_numpy())
    return np.column_stack(columns) if columns else np.zeros((frame.height, 0))


class PolarsArrearsData:
    """``ArrearsDataPort``: training rows and the rows of the current month."""

    def __init__(
        self,
        climate: ClimateOutlook,
        policy: ProvisionPolicy = DEFAULT_POLICY,
        *,
        warmup_months: int = 6,
        test_months: int = 12,
        max_train_rows: int = 700_000,
        seed: int = 42,
    ) -> None:
        self._climate = climate
        self._policy = policy
        self._warmup = warmup_months
        self._test_months = test_months
        self._max_train_rows = max_train_rows
        self._seed = seed

    def _check_sync(self, snapshot: pl.DataFrame) -> str:
        portfolio_until = str(snapshot["periodo"].max())
        climate_until = self._climate.last_period()
        if portfolio_until != climate_until:
            raise PortfolioOutOfSyncError(portfolio_until, climate_until)
        return portfolio_until

    def _with_climate(
        self,
        rows: pl.DataFrame,
        wide: pl.DataFrame,
        observed: pl.DataFrame,
        rules: tuple[HorizonRule, ...],
    ) -> pl.DataFrame:
        joined = rows.join(
            wide, left_on=["ubigeo_negocio", "periodo"], right_on=["ubigeo", ISSUE], how="left"
        ).join(
            observed,
            left_on=["ubigeo_negocio", "periodo"],
            right_on=["ubigeo", "periodo"],
            how="left",
        )
        present = [c for c in PROB_COLUMNS if c in joined.columns]
        probs = joined.select(present).cast(pl.Float64).fill_null(np.nan).to_numpy()
        horizon = joined["horizonte"].cast(pl.Int64).to_numpy()
        window = climate_window(probs, horizon, rules)
        return joined.with_columns(
            *(pl.Series(name, values) for name, values in window.items()),
            pl.col("emergencia_zona").fill_null(0.0),
            pl.col("emergencias_zona_6m").fill_null(0.0),
        ).with_columns(pl.col(c).fill_nan(None) for c in window)

    @staticmethod
    def _wide(history: pl.DataFrame) -> pl.DataFrame:
        wide = history.pivot(on=HORIZON, index=["ubigeo", ISSUE], values=PROBABILITY)
        return wide.rename({c: f"p{c}" for c in wide.columns if c not in ("ubigeo", ISSUE)})

    def _provisions(self, frame: pl.DataFrame) -> NDArray[np.float64]:
        parts = frame.select(SPLIT_COLUMNS).cast(pl.Float64).to_numpy()
        kinds = np.array([TYPE_INDEX[k] for k in frame["tipo_credito"].to_list()])
        eligible = frame["elegible_planilla"].cast(pl.Int64).to_numpy()
        pledge = frame["pignoraticio"].cast(pl.Int64).to_numpy()
        return provisions_by_bucket(parts, kinds, eligible, pledge, rate_table(self._policy))

    def _split(self, frame: pl.DataFrame, levels: dict[str, tuple[str, ...]]) -> ArrearsSplit:
        y = frame["tramo_objetivo"].cast(pl.Int64).to_numpy()
        by_bucket = self._provisions(frame)
        return ArrearsSplit(
            x=encode(frame, levels),
            y=y,
            horizon=frame["horizonte"].cast(pl.Int64).to_numpy(),
            current_bucket=frame["tramo_actual"].cast(pl.Int64).to_numpy(),
            issue_period=tuple(frame["periodo"].to_list()),
            ubigeo=tuple(frame["ubigeo_negocio"].to_list()),
            credit_type=tuple(frame["tipo_credito"].to_list()),
            rubro=tuple(frame["rubro_actividad"].to_list()),
            provision_by_bucket=by_bucket,
            realized_provision=by_bucket[np.arange(y.size), y],
            constituted=frame["provision_constituida"].cast(pl.Float64).to_numpy(),
        )

    # -- training ----------------------------------------------------------------------------

    def training_data(self, portfolio_dir: str, progress: Progress = _quiet) -> ArrearsTrainingData:
        clients, credits, snapshot = read_portfolio(portfolio_dir)
        last = self._check_sync(snapshot)
        first = str(snapshot["periodo"].min())
        first_issue = add_months(first, self._warmup)
        test_from = add_months(last, -(self._test_months - 1))
        progress("Armando el historial de cada crédito ...")
        base = base_rows(clients, credits, snapshot)
        issue = base.filter(pl.col("periodo") >= first_issue)
        targets = base.select(
            "credito_id",
            pl.col("t").alias("t_objetivo"),
            pl.col("tramo_actual").alias("tramo_objetivo"),
        )
        rows = pl.concat(
            [
                issue.with_columns(
                    pl.lit(h, dtype=pl.Int64).alias("horizonte"),
                    (pl.col("t") + h).alias("t_objetivo"),
                ).join(targets, on=["credito_id", "t_objetivo"], how="inner")
                for h in range(1, MAX_WINDOW + 1)
            ]
        )
        progress("Calculando el pronóstico de clima que se habría visto cada mes ...")
        ubigeos = sorted(set(rows["ubigeo_negocio"].to_list()))
        rules = self._climate.rules(MAX_WINDOW)
        history = self._climate.history(ubigeos, first_issue, MAX_WINDOW)
        observed = self._climate.observed(ubigeos, first)
        rows = self._with_climate(rows, self._wide(history), observed, rules)
        rows = rows.drop_nulls(subset=["clima_prob_mes"])

        test_t = month_index(test_from)
        train = rows.filter(pl.col("t_objetivo") < test_t)
        test = rows.filter(pl.col("t") >= test_t)
        if train.height > self._max_train_rows:
            train = train.sample(self._max_train_rows, seed=self._seed)
        levels = {
            name: tuple(sorted({str(v) for v in train[name].to_list() if v is not None}))
            for name in CATEGORICAL_FEATURES
        }
        train_until = add_months(test_from, -1)
        return ArrearsTrainingData(
            portfolio_dir=portfolio_dir,
            features=ARREARS_FEATURES,
            categorical=CATEGORICAL_FEATURES,
            category_levels=levels,
            train=self._split(train, levels),
            test=self._split(test, levels),
            train_until=train_until,
            test_from=test_from,
            data_until=last,
        )

    # -- current month -----------------------------------------------------------------------

    def current(
        self,
        portfolio_dir: str,
        months: int,
        progress: Progress = _quiet,
        category_levels: dict[str, tuple[str, ...]] | None = None,
    ) -> CurrentPortfolio:
        clients, credits, snapshot = read_portfolio(portfolio_dir)
        last = self._check_sync(snapshot)
        base = base_rows(clients, credits, snapshot)
        now = base.filter(pl.col("periodo") == last).sort("credito_id")
        progress(f"Pronóstico de clima de {add_months(last, 1)} a {add_months(last, months)} ...")
        rules = self._climate.rules(months)
        outlook = self._climate.outlook(months)
        wide = self._wide(outlook)
        observed = self._climate.observed(sorted(set(now["ubigeo_negocio"].to_list())), last)
        levels = category_levels or {
            name: tuple(sorted({str(v) for v in now[name].to_list() if v is not None}))
            for name in CATEGORICAL_FEATURES
        }
        features = {}
        for h in range(1, months + 1):
            rows = self._with_climate(
                now.with_columns(pl.lit(h, dtype=pl.Int64).alias("horizonte")),
                wide,
                observed,
                rules,
            )
            features[h] = encode(rows, levels)
        positions = tuple(
            CreditPosition(
                credito_id=r["credito_id"],
                cliente_id=r["cliente_id"],
                nombre_cliente=r["nombre_cliente"],
                asesor_id=r["asesor_id"],
                agencia_id=r["agencia_id"],
                ubigeo=r["ubigeo_negocio"],
                tipo_credito=r["tipo_credito"],
                rubro_actividad=r["rubro_actividad"],
                saldo_capital=float(r["saldo_capital"]),
                sk_sin_garantia=float(r["sk_sin_garantia"]),
                sk_gar_preferida=float(r["sk_gar_preferida"]),
                sk_gar_muy_rapida=float(r["sk_gar_muy_rapida"]),
                sk_gar_autoliquidable=float(r["sk_gar_autoliquidable"]),
                elegible_planilla=bool(r["elegible_planilla"]),
                pignoraticio=bool(r["pignoraticio"]),
                dias_atraso=int(r["dias_atraso"]),
                provision_constituida=float(r["provision_constituida"]),
            )
            for r in now.to_dicts()
        )
        probs_by_district: dict[str, list[float]] = {}
        for r in wide.filter(pl.col(ISSUE) == last).to_dicts():
            values = [r.get(f"p{h}") for h in range(1, months + 1)]
            if all(v is not None for v in values):
                probs_by_district[str(r["ubigeo"])] = [float(v) for v in values]  # type: ignore[arg-type]
        district_outlook = tuple(
            DistrictOutlook(district=d, probabilities=tuple(probs_by_district[d.ubigeo]))
            for d in self._climate.districts()
            if d.ubigeo in probs_by_district
        )
        return CurrentPortfolio(
            data_until=last,
            credits=positions,
            features=features,
            outlook=district_outlook,
            rules=rules,
        )


def month_index(period: str) -> int:
    """Same numbering as ``period_index``."""
    year, month = period.split("-")
    return int(year) * 12 + int(month) - 1
