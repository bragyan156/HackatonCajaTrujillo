"""Polars implementations of ``CleaningStepPort``. Tables are ``polars.DataFrame``."""

from collections.abc import Mapping
from typing import Any

import polars as pl

from core.modules.cleaning.application.ports import CleaningStepPort
from core.modules.cleaning.domain.entities import StepType
from core.modules.cleaning.domain.errors import InvalidCleaningStepError

_DTYPES: dict[str, Any] = {
    "int": pl.Int64,
    "float": pl.Float64,
    "str": pl.String,
    "bool": pl.Boolean,
    "date": pl.Date,
    "datetime": pl.Datetime,
}


def _columns(df: pl.DataFrame, params: Mapping[str, Any], *, numeric: bool = False) -> list[str]:
    requested = params.get("columns")
    if requested is None:
        return [c for c, t in df.schema.items() if t.is_numeric()] if numeric else list(df.columns)
    missing = [c for c in requested if c not in df.columns]
    if missing:
        raise InvalidCleaningStepError(f"Unknown columns: {', '.join(missing)}")
    return list(requested)


class DedupeStep:
    step_type = StepType.DEDUPE

    def apply(self, table: pl.DataFrame, params: Mapping[str, Any]) -> pl.DataFrame:
        return table.unique(
            subset=_columns(table, {"columns": params.get("subset")})
            if params.get("subset")
            else None,
            maintain_order=True,
        )


class NullStrategyStep:
    """``strategy``: drop | mean | median | zero | constant (with ``value``)."""

    step_type = StepType.NULL_STRATEGY

    def apply(self, table: pl.DataFrame, params: Mapping[str, Any]) -> pl.DataFrame:
        strategy = params.get("strategy", "drop")
        cols = _columns(table, params)
        if strategy == "drop":
            return table.drop_nulls(subset=cols)
        exprs: list[pl.Expr] = []
        for name in cols:
            col = pl.col(name)
            if strategy in ("mean", "median"):
                if not table.schema[name].is_numeric():
                    continue
                exprs.append(col.fill_null(col.mean() if strategy == "mean" else col.median()))
            elif strategy == "zero":
                if table.schema[name].is_numeric():
                    exprs.append(col.fill_null(0))
            elif strategy == "constant":
                if params.get("value") is None:
                    raise InvalidCleaningStepError("strategy 'constant' needs a value")
                exprs.append(col.fill_null(params["value"]))
            else:
                raise InvalidCleaningStepError(f"Unknown null strategy {strategy!r}")
        return table.with_columns(exprs) if exprs else table


class CastStep:
    """``columns``: mapping of column name to int | float | str | bool | date | datetime."""

    step_type = StepType.CAST

    def apply(self, table: pl.DataFrame, params: Mapping[str, Any]) -> pl.DataFrame:
        mapping = params.get("columns")
        if not isinstance(mapping, Mapping) or not mapping:
            raise InvalidCleaningStepError("cast needs a non-empty 'columns' mapping")
        exprs = []
        for name, kind in mapping.items():
            if name not in table.columns or kind not in _DTYPES:
                raise InvalidCleaningStepError(f"Cannot cast {name!r} to {kind!r}")
            exprs.append(pl.col(name).cast(_DTYPES[kind], strict=False))
        return table.with_columns(exprs)


class OutlierStep:
    """``method``: iqr (``threshold`` 1.5) | zscore (``threshold`` 3); ``action``: drop | clip."""

    step_type = StepType.OUTLIER

    def apply(self, table: pl.DataFrame, params: Mapping[str, Any]) -> pl.DataFrame:
        method = params.get("method", "iqr")
        action = params.get("action", "drop")
        if method not in ("iqr", "zscore") or action not in ("drop", "clip"):
            raise InvalidCleaningStepError("outlier needs method iqr|zscore and action drop|clip")
        threshold = float(params.get("threshold", 1.5 if method == "iqr" else 3.0))
        result = table
        for name in _columns(table, params, numeric=True):
            col = pl.col(name)
            if method == "iqr":
                q1, q3 = col.quantile(0.25), col.quantile(0.75)
                low, high = q1 - threshold * (q3 - q1), q3 + threshold * (q3 - q1)
            else:
                mean, std = col.mean(), col.std()
                low, high = mean - threshold * std, mean + threshold * std
            bounds = result.select(low.alias("low"), high.alias("high")).row(0)
            if bounds[0] is None or bounds[1] is None:
                continue
            if action == "drop":
                result = result.filter(col.is_null() | col.is_between(bounds[0], bounds[1]))
            else:
                result = result.with_columns(col.clip(bounds[0], bounds[1]))
        return result


class NormalizeStep:
    """``method``: minmax (default) | zscore, over numeric columns."""

    step_type = StepType.NORMALIZE

    def apply(self, table: pl.DataFrame, params: Mapping[str, Any]) -> pl.DataFrame:
        method = params.get("method", "minmax")
        if method not in ("minmax", "zscore"):
            raise InvalidCleaningStepError(f"Unknown normalization {method!r}")
        exprs = []
        for name in _columns(table, params, numeric=True):
            col = pl.col(name).cast(pl.Float64)
            if method == "minmax":
                span = col.max() - col.min()
                exprs.append(pl.when(span == 0).then(0.0).otherwise((col - col.min()) / span))
            else:
                std = col.std()
                exprs.append(pl.when(std == 0).then(0.0).otherwise((col - col.mean()) / std))
            exprs[-1] = exprs[-1].alias(name)
        return table.with_columns(exprs) if exprs else table


def default_steps() -> dict[StepType, CleaningStepPort]:
    steps: list[CleaningStepPort] = [
        DedupeStep(),
        NullStrategyStep(),
        CastStep(),
        OutlierStep(),
        NormalizeStep(),
    ]
    return {s.step_type: s for s in steps}
