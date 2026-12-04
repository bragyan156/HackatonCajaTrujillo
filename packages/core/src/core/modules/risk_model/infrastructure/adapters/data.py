"""Load the district x month parquet into numpy arrays per temporal partition."""

import json
from pathlib import Path

import numpy as np
import polars as pl

from core.modules.risk_model.domain.entities import (
    NO_REGION,
    PERIOD_COLUMN,
    REGION_COLUMNS,
    SPLIT_COLUMN,
    SPLITS,
    TARGET_COLUMN,
    DatasetSplit,
    ExperimentData,
)
from core.modules.risk_model.domain.errors import DatasetNotFoundError, InvalidExperimentDataError


def read_feature_list(dataset_path: Path) -> tuple[str, ...]:
    """The exact feature list of ``features.json`` next to the parquet (keys of ``features``)."""
    meta = dataset_path.with_name("features.json")
    if not meta.is_file():
        raise InvalidExperimentDataError(f"falta {meta}, que lista las variables")
    features = json.loads(meta.read_text(encoding="utf-8")).get("features")
    if not isinstance(features, dict) or not features:
        raise InvalidExperimentDataError(f"{meta} no tiene la clave 'features'")
    return tuple(str(name) for name in features)


def _regions(frame: pl.DataFrame) -> tuple[str, ...]:
    expr = pl.lit(NO_REGION)
    for column, label in reversed(REGION_COLUMNS.items()):
        expr = pl.when(pl.col(column) == 1).then(pl.lit(label)).otherwise(expr)
    return tuple(frame.select(expr.alias("r"))["r"].to_list())


def frame_to_split(name: str, frame: pl.DataFrame, features: tuple[str, ...]) -> DatasetSplit:
    present = [c for c in REGION_COLUMNS if c in frame.columns]
    regions = (
        _regions(frame) if len(present) == len(REGION_COLUMNS) else (NO_REGION,) * frame.height
    )
    return DatasetSplit(
        name=name,
        x=frame.select(features).cast(pl.Float64).to_numpy(),
        y=frame[TARGET_COLUMN].cast(pl.Int64).to_numpy(),
        years=frame[PERIOD_COLUMN].str.slice(0, 4).cast(pl.Int64).to_numpy(),
        regions=regions,
    )


class ParquetExperimentData:
    """Reads ``dataset.parquet`` and splits it by the ``split`` column (never at random)."""

    def __init__(self, features: tuple[str, ...] | None = None) -> None:
        self._features = features

    def load(self, dataset_path: str) -> ExperimentData:
        path = Path(dataset_path)
        if not path.is_file():
            raise DatasetNotFoundError(dataset_path)
        features = self._features or read_feature_list(path)
        frame = pl.read_parquet(path)
        needed = [*features, TARGET_COLUMN, SPLIT_COLUMN, PERIOD_COLUMN]
        missing = [c for c in needed if c not in frame.columns]
        if missing:
            raise InvalidExperimentDataError(f"faltan columnas en el dataset: {missing}")
        nulls = [c for c in features if frame[c].null_count() or frame[c].is_nan().any()]
        if nulls:
            raise InvalidExperimentDataError(f"variables con valores faltantes: {nulls}")
        splits = {
            name: frame_to_split(name, frame.filter(pl.col(SPLIT_COLUMN) == name), features)
            for name in SPLITS
        }
        empty = [name for name, s in splits.items() if s.rows == 0]
        if empty:
            raise InvalidExperimentDataError(f"particiones vacías: {empty}")
        if any(np.unique(s.y).size < 2 for s in splits.values()):
            raise InvalidExperimentDataError("cada partición necesita positivos y negativos")
        return ExperimentData(
            dataset_path=str(path),
            features=features,
            train=splits["train"],
            valid=splits["valid"],
            test=splits["test"],
        )
