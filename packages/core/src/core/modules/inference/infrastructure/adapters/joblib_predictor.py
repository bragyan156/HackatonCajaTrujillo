import io
from collections.abc import Mapping, Sequence
from typing import Any

import polars as pl

from core.modules.inference.application.ports import PredictedTable
from core.modules.inference.domain.errors import InvalidPredictionInputError
from core.shared.infrastructure.ml.artifact import ModelBundle, load_bundle


class JoblibModelPredictor:
    """``PredictorPort`` for artifacts written by the sklearn trainer."""

    def load(self, artifact: bytes) -> ModelBundle:
        return load_bundle(artifact)

    def predict(self, model: ModelBundle, rows: Sequence[Mapping[str, Any]]) -> list[Any]:
        frame = pl.DataFrame(
            {c: [row.get(c) for row in rows] for c in model.feature_columns}, strict=False
        )
        return self._predict_frame(model, frame)

    def predict_parquet(self, model: ModelBundle, parquet: bytes) -> PredictedTable:
        frame = pl.read_parquet(io.BytesIO(parquet))
        predictions = self._predict_frame(model, frame.select(self._require(model, frame)))
        out = frame.with_columns(pl.Series("prediction", predictions, strict=False))
        buffer = io.BytesIO()
        out.write_parquet(buffer)
        return PredictedTable(buffer.getvalue(), out.height)

    @staticmethod
    def _require(model: ModelBundle, frame: pl.DataFrame) -> list[str]:
        missing = [c for c in model.feature_columns if c not in frame.columns]
        if missing:
            raise InvalidPredictionInputError(f"Missing feature columns: {', '.join(missing)}")
        return list(model.feature_columns)

    def _predict_frame(self, model: ModelBundle, frame: pl.DataFrame) -> list[Any]:
        columns = self._require(model, frame)
        x = frame.select(columns)
        if x.null_count().sum_horizontal().item() > 0:
            raise InvalidPredictionInputError("Feature values must not be null or missing")
        try:
            result = model.estimator.predict(x.to_numpy())
        except (ValueError, TypeError) as exc:
            raise InvalidPredictionInputError(f"Prediction failed: {exc}") from exc
        return [v.item() if hasattr(v, "item") else v for v in result]
