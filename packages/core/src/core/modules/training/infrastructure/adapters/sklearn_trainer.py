import asyncio
import io
import math
from collections.abc import Mapping
from typing import Any

import polars as pl
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from core.modules.training.application.ports import TrainedModel
from core.modules.training.domain.entities import Algorithm
from core.modules.training.domain.errors import InvalidTrainingRequestError
from core.shared.infrastructure.ml.artifact import ModelBundle, dump_bundle

_MIN_ROWS = 5


class SklearnModelTrainer:
    """``ModelTrainerPort`` with scikit-learn. Features are the numeric columns except the target.

    random_forest is a classifier unless the target is a float column; logistic_regression is
    always a classifier and linear_regression always a regressor.
    """

    async def train(
        self,
        parquet: bytes,
        target_column: str,
        algorithm: Algorithm,
        hyperparameters: Mapping[str, Any],
    ) -> TrainedModel:
        return await asyncio.to_thread(
            self._train, parquet, target_column, algorithm, hyperparameters
        )

    @staticmethod
    def _train(
        parquet: bytes, target: str, algorithm: Algorithm, hyperparameters: Mapping[str, Any]
    ) -> TrainedModel:
        frame = pl.read_parquet(io.BytesIO(parquet))
        if target not in frame.columns:
            raise InvalidTrainingRequestError(f"Unknown target column {target!r}")
        features = [c for c, t in frame.schema.items() if c != target and t.is_numeric()]
        if not features:
            raise InvalidTrainingRequestError("The dataset has no numeric feature columns")
        frame = frame.select([*features, target]).drop_nulls()
        if frame.height < _MIN_ROWS:
            raise InvalidTrainingRequestError(
                f"Need at least {_MIN_ROWS} complete rows to train, got {frame.height}"
            )

        regression = algorithm is Algorithm.LINEAR_REGRESSION or (
            algorithm is Algorithm.RANDOM_FOREST and frame.schema[target].is_float()
        )
        if regression and not frame.schema[target].is_numeric():
            raise InvalidTrainingRequestError("Regression needs a numeric target column")
        try:
            estimator: Any
            if algorithm is Algorithm.LINEAR_REGRESSION:
                estimator = LinearRegression(**hyperparameters)
            elif algorithm is Algorithm.LOGISTIC_REGRESSION:
                estimator = LogisticRegression(max_iter=1000, **hyperparameters)
            else:
                params = {"random_state": 42, **hyperparameters}
                estimator = (
                    RandomForestRegressor(**params)
                    if regression
                    else RandomForestClassifier(**params)
                )
        except TypeError as exc:
            raise InvalidTrainingRequestError(f"Invalid hyperparameters: {exc}") from exc

        x = frame.select(features).to_numpy()
        y = frame[target].to_numpy()
        try:
            x_train, x_test, y_train, y_test = train_test_split(
                x, y, test_size=0.2, random_state=42
            )
            estimator.fit(x_train, y_train)
            predicted = estimator.predict(x_test)
        except ValueError as exc:
            raise InvalidTrainingRequestError(f"Training failed: {exc}") from exc

        if regression:
            r2 = float(r2_score(y_test, predicted)) if len(y_test) > 1 else 0.0
            metrics = {
                "r2": r2 if math.isfinite(r2) else 0.0,
                "mae": float(mean_absolute_error(y_test, predicted)),
            }
        else:
            metrics = {
                "accuracy": float(accuracy_score(y_test, predicted)),
                "f1_macro": float(f1_score(y_test, predicted, average="macro")),
            }
        metrics.update({"train_rows": len(y_train), "test_rows": len(y_test)})
        bundle = ModelBundle(
            estimator=estimator,
            feature_columns=tuple(features),
            target_column=target,
            algorithm=algorithm.value,
            task="regression" if regression else "classification",
        )
        return TrainedModel(artifact=dump_bundle(bundle), metrics=metrics)
