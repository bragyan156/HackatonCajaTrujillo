"""Arrears model candidates: classifiers over the 7 arrears buckets.

Multiclass log loss keeps the bucket probabilities usable as probabilities, which the expected
provision needs. Each family receives the same rows and variables; categories (activity,
premises...) go in as native categorical features where the library supports them. Boosting
chooses its number of trees on the latest months (not on random rows: the rows of one credit
are near copies), then refits on everything.
"""

import json
import math
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from numpy.typing import NDArray

from core.modules.credit_risk.domain.entities import (
    ArrearsSplit,
    ArrearsTrainingData,
    ArrearsTrainingSummary,
)
from core.modules.credit_risk.domain.errors import ArrearsModelNotFoundError
from core.modules.credit_risk.domain.metrics import month_number
from core.modules.credit_risk.domain.sbs import N_BUCKETS

Progress = Callable[[str], None]
Params = dict[str, float | int | str]
MODEL_FILE = "arrears_model.joblib"
SUMMARY_FILE = "arrears_model.json"
EARLY_STOP_FRACTION = 0.1
EARLY_STOP_MONTHS = 6


@dataclass(slots=True)
class SklearnArrearsModel:
    """Any fitted estimator with ``predict_proba`` and ``classes_`` (scikit-learn API)."""

    name: str
    features: tuple[str, ...]
    category_levels: dict[str, tuple[str, ...]]
    estimator: Any
    info: dict[str, Any] = field(default_factory=dict)

    def predict_proba(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        """(n, 7), with a zero column for any bucket the training data never had."""
        raw = np.asarray(self.estimator.predict_proba(x), dtype=np.float64)
        out = np.zeros((x.shape[0], N_BUCKETS))
        out[:, np.asarray(self.estimator.classes_, dtype=np.int64)] = raw
        return out


class RelabelledEstimator:
    """Fits on labels ``0..k-1`` (XGBoost needs them contiguous) and reports the real ones."""

    def __init__(self, estimator: Any, classes: NDArray[np.int64]) -> None:
        self.estimator = estimator
        self.classes_ = classes

    def predict_proba(self, x: NDArray[np.float64]) -> Any:
        return self.estimator.predict_proba(x)


class CatBoostEstimator:
    """CatBoost wants categorical columns as integers, not floats with NaN."""

    def __init__(self, estimator: Any, categorical: list[int]) -> None:
        self.estimator = estimator
        self.categorical = categorical
        self.classes_ = np.asarray(estimator.classes_, dtype=np.int64)

    @staticmethod
    def frame(x: NDArray[np.float64], categorical: list[int]) -> Any:
        import pandas as pd  # type: ignore[import-untyped]

        frame = pd.DataFrame(x, columns=[f"f{i}" for i in range(x.shape[1])])
        for i in categorical:
            frame[f"f{i}"] = np.nan_to_num(x[:, i], nan=-1.0).astype(np.int64)
        return frame

    def predict_proba(self, x: NDArray[np.float64]) -> Any:
        return self.estimator.predict_proba(self.frame(x, self.categorical))


def _holdout(split: ArrearsSplit, seed: int) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    """Rows to fit and rows to stop boosting early.

    The stop rows are the last ``EARLY_STOP_MONTHS`` target months: the rows of one credit are
    very alike, so random rows would let the model memorise credits and stop far too late.
    Falls back to random rows when the history is too short for a time cut.
    """
    issue = np.array([month_number(p) for p in split.issue_period], dtype=np.int64)
    target = issue + split.horizon
    late = target > target.max() - EARLY_STOP_MONTHS
    if 0.02 <= late.mean() <= 0.4:
        return np.flatnonzero(~late), np.flatnonzero(late)
    order = np.random.default_rng(seed).permutation(split.rows)
    cut = max(int(split.rows * EARLY_STOP_FRACTION), 1)
    return np.sort(order[cut:]), np.sort(order[:cut])


class _Trainer:
    name = ""
    label = ""

    def __init__(self, seed: int, params: Params) -> None:
        self._seed = seed
        self._params: dict[str, Any] = dict(params)

    @property
    def params(self) -> Params:
        return dict(self._params)

    def fit(
        self, data: ArrearsTrainingData, train: ArrearsSplit, progress: Progress
    ) -> SklearnArrearsModel:
        progress(f"      ajustando con {train.rows:,} filas y {len(data.features)} variables")
        started = time.perf_counter()
        estimator, extra = self._fit(data, train)
        seconds = time.perf_counter() - started
        info: dict[str, Any] = {
            "label": self.label,
            "params": self.params,
            "train_seconds": round(seconds, 1),
        }
        return SklearnArrearsModel(
            name=self.name,
            features=data.features,
            category_levels=data.category_levels,
            estimator=estimator,
            info=info | extra,
        )

    def _fit(self, data: ArrearsTrainingData, train: ArrearsSplit) -> tuple[Any, dict[str, Any]]:
        raise NotImplementedError

    @staticmethod
    def _categorical(data: ArrearsTrainingData) -> list[int]:
        return [i for i, name in enumerate(data.features) if name in data.categorical]


class _Booster(_Trainer):
    """Boosting in two steps: the number of trees is chosen on the latest months, then the
    model is refitted on every row with that number (so the latest months are learnt too)."""

    def _fit(self, data: ArrearsTrainingData, train: ArrearsSplit) -> tuple[Any, dict[str, Any]]:
        fit_rows, stop_rows = _holdout(train, self._seed)
        best = self._best_iterations(data, train, fit_rows, stop_rows)
        estimator = self._final(data, train, best)
        return estimator, {"iterations": best, "early_stop_rows": int(stop_rows.size)}

    def _best_iterations(
        self,
        data: ArrearsTrainingData,
        train: ArrearsSplit,
        fit_rows: NDArray[np.int64],
        stop_rows: NDArray[np.int64],
    ) -> int:
        raise NotImplementedError

    def _final(self, data: ArrearsTrainingData, train: ArrearsSplit, iterations: int) -> Any:
        raise NotImplementedError


class LogisticArrearsTrainer(_Trainer):
    """Linear reference: one-hot categories (and the current bucket), scaled numbers."""

    name = "regresion_logistica"
    label = "Regresión logística multinomial"

    def __init__(self, *, c: float = 1.0, max_iter: int = 300, seed: int = 42) -> None:
        super().__init__(seed, {"C": c, "max_iter": max_iter})

    def _fit(self, data: ArrearsTrainingData, train: ArrearsSplit) -> tuple[Any, dict[str, Any]]:
        from sklearn.compose import ColumnTransformer
        from sklearn.impute import SimpleImputer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import OneHotEncoder, StandardScaler

        one_hot = [*self._categorical(data), data.features.index("tramo_actual")]
        numeric = [i for i in range(len(data.features)) if i not in one_hot]
        prepare = ColumnTransformer(
            [
                (
                    "categorias",
                    make_pipeline(
                        SimpleImputer(strategy="constant", fill_value=-1.0),
                        OneHotEncoder(handle_unknown="ignore"),
                    ),
                    one_hot,
                ),
                (
                    "numeros",
                    make_pipeline(
                        SimpleImputer(strategy="median", add_indicator=True), StandardScaler()
                    ),
                    numeric,
                ),
            ]
        )
        estimator = make_pipeline(
            prepare,
            LogisticRegression(C=float(self._params["C"]), max_iter=int(self._params["max_iter"])),
        )
        estimator.fit(train.x, train.y)
        return estimator, {"iterations": int(np.max(estimator[-1].n_iter_))}


class HistGradientBoostingArrearsTrainer(_Booster):
    name = "hist_gradient_boosting"
    label = "HistGradientBoosting (scikit-learn)"

    def __init__(
        self,
        *,
        max_iter: int = 1000,
        learning_rate: float = 0.05,
        max_leaf_nodes: int = 31,
        min_samples_leaf: int = 300,
        l2_regularization: float = 2.0,
        seed: int = 42,
    ) -> None:
        super().__init__(
            seed,
            {
                "max_iter": max_iter,
                "learning_rate": learning_rate,
                "max_leaf_nodes": max_leaf_nodes,
                "min_samples_leaf": min_samples_leaf,
                "l2_regularization": l2_regularization,
            },
        )

    def _estimator(self, data: ArrearsTrainingData, **overrides: Any) -> Any:
        from sklearn.ensemble import HistGradientBoostingClassifier

        return HistGradientBoostingClassifier(
            loss="log_loss",
            categorical_features=[name in data.categorical for name in data.features],
            random_state=self._seed,
            **(self._params | overrides),
        )

    def _best_iterations(
        self,
        data: ArrearsTrainingData,
        train: ArrearsSplit,
        fit_rows: NDArray[np.int64],
        stop_rows: NDArray[np.int64],
    ) -> int:
        estimator = self._estimator(data, early_stopping=True, n_iter_no_change=30)
        estimator.fit(
            train.x[fit_rows], train.y[fit_rows], X_val=train.x[stop_rows], y_val=train.y[stop_rows]
        )
        return max(int(estimator.n_iter_) - 30, 1)

    def _final(self, data: ArrearsTrainingData, train: ArrearsSplit, iterations: int) -> Any:
        estimator = self._estimator(data, max_iter=iterations, early_stopping=False)
        estimator.fit(train.x, train.y)
        return estimator


class LightGbmArrearsTrainer(_Booster):
    name = "lightgbm"
    label = "LightGBM"

    def __init__(
        self,
        *,
        n_estimators: int = 2000,
        learning_rate: float = 0.04,
        num_leaves: int = 31,
        min_child_samples: int = 300,
        reg_lambda: float = 2.0,
        subsample: float = 0.8,
        colsample_bytree: float = 0.8,
        seed: int = 42,
    ) -> None:
        super().__init__(
            seed,
            {
                "n_estimators": n_estimators,
                "learning_rate": learning_rate,
                "num_leaves": num_leaves,
                "min_child_samples": min_child_samples,
                "reg_lambda": reg_lambda,
                "subsample": subsample,
                "colsample_bytree": colsample_bytree,
            },
        )

    def _estimator(self, **overrides: Any) -> Any:
        import lightgbm as lgb

        return lgb.LGBMClassifier(
            objective="multiclass",
            subsample_freq=1,
            random_state=self._seed,
            n_jobs=-1,
            verbose=-1,
            **(self._params | overrides),
        )

    def _best_iterations(
        self,
        data: ArrearsTrainingData,
        train: ArrearsSplit,
        fit_rows: NDArray[np.int64],
        stop_rows: NDArray[np.int64],
    ) -> int:
        import lightgbm as lgb

        estimator = self._estimator()
        estimator.fit(
            train.x[fit_rows],
            train.y[fit_rows],
            eval_set=[(train.x[stop_rows], train.y[stop_rows])],
            categorical_feature=self._categorical(data),
            callbacks=[lgb.early_stopping(50, verbose=False)],
        )
        return max(int(estimator.best_iteration_ or 1), 1)

    def _final(self, data: ArrearsTrainingData, train: ArrearsSplit, iterations: int) -> Any:
        estimator = self._estimator(n_estimators=iterations)
        estimator.fit(train.x, train.y, categorical_feature=self._categorical(data))
        return estimator


class XGBoostArrearsTrainer(_Booster):
    name = "xgboost"
    label = "XGBoost"

    def __init__(
        self,
        *,
        n_estimators: int = 2000,
        learning_rate: float = 0.05,
        max_depth: int = 6,
        min_child_weight: float = 20.0,
        subsample: float = 0.8,
        colsample_bytree: float = 0.8,
        reg_lambda: float = 2.0,
        seed: int = 42,
    ) -> None:
        super().__init__(
            seed,
            {
                "n_estimators": n_estimators,
                "learning_rate": learning_rate,
                "max_depth": max_depth,
                "min_child_weight": min_child_weight,
                "subsample": subsample,
                "colsample_bytree": colsample_bytree,
                "reg_lambda": reg_lambda,
            },
        )

    def _estimator(self, data: ArrearsTrainingData, **overrides: Any) -> Any:
        import xgboost as xgb

        return xgb.XGBClassifier(
            objective="multi:softprob",
            tree_method="hist",
            enable_categorical=True,
            feature_types=["c" if n in data.categorical else "q" for n in data.features],
            max_cat_to_onehot=1,
            eval_metric="mlogloss",
            n_jobs=-1,
            random_state=self._seed,
            **(self._params | overrides),
        )

    def _best_iterations(
        self,
        data: ArrearsTrainingData,
        train: ArrearsSplit,
        fit_rows: NDArray[np.int64],
        stop_rows: NDArray[np.int64],
    ) -> int:
        classes = np.unique(train.y)
        y = np.searchsorted(classes, train.y)
        estimator = self._estimator(data, early_stopping_rounds=50)
        estimator.fit(
            train.x[fit_rows],
            y[fit_rows],
            eval_set=[(train.x[stop_rows], y[stop_rows])],
            verbose=False,
        )
        return int(estimator.best_iteration) + 1

    def _final(self, data: ArrearsTrainingData, train: ArrearsSplit, iterations: int) -> Any:
        classes = np.unique(train.y)
        estimator = self._estimator(data, n_estimators=iterations)
        estimator.fit(train.x, np.searchsorted(classes, train.y), verbose=False)
        return RelabelledEstimator(estimator, classes)


class CatBoostArrearsTrainer(_Booster):
    """Categories as one-hot (all have few levels): CatBoost's target statistics are the
    slowest part of a multiclass fit."""

    name = "catboost"
    label = "CatBoost"

    def __init__(
        self,
        *,
        iterations: int = 1000,
        learning_rate: float = 0.1,
        depth: int = 6,
        l2_leaf_reg: float = 3.0,
        one_hot_max_size: int = 32,
        seed: int = 42,
    ) -> None:
        super().__init__(
            seed,
            {
                "iterations": iterations,
                "learning_rate": learning_rate,
                "depth": depth,
                "l2_leaf_reg": l2_leaf_reg,
                "one_hot_max_size": one_hot_max_size,
            },
        )

    def _estimator(self, **overrides: Any) -> Any:
        from catboost import CatBoostClassifier

        return CatBoostClassifier(
            loss_function="MultiClass",
            random_seed=self._seed,
            verbose=False,
            allow_writing_files=False,
            thread_count=-1,
            **(self._params | overrides),
        )

    def _pool(self, data: ArrearsTrainingData, x: NDArray[np.float64], y: Any) -> Any:
        from catboost import Pool

        categorical = self._categorical(data)
        return Pool(CatBoostEstimator.frame(x, categorical), y, cat_features=categorical)

    def _best_iterations(
        self,
        data: ArrearsTrainingData,
        train: ArrearsSplit,
        fit_rows: NDArray[np.int64],
        stop_rows: NDArray[np.int64],
    ) -> int:
        estimator = self._estimator(od_type="Iter", od_wait=50, use_best_model=True)
        estimator.fit(
            self._pool(data, train.x[fit_rows], train.y[fit_rows]),
            eval_set=self._pool(data, train.x[stop_rows], train.y[stop_rows]),
        )
        return int(estimator.get_best_iteration() or 0) + 1

    def _final(self, data: ArrearsTrainingData, train: ArrearsSplit, iterations: int) -> Any:
        estimator = self._estimator(iterations=iterations)
        estimator.fit(self._pool(data, train.x, train.y))
        return CatBoostEstimator(estimator, self._categorical(data))


ARREARS_TRAINERS: dict[str, Callable[[], _Trainer]] = {
    LogisticArrearsTrainer.name: LogisticArrearsTrainer,
    HistGradientBoostingArrearsTrainer.name: HistGradientBoostingArrearsTrainer,
    LightGbmArrearsTrainer.name: LightGbmArrearsTrainer,
    XGBoostArrearsTrainer.name: XGBoostArrearsTrainer,
    CatBoostArrearsTrainer.name: CatBoostArrearsTrainer,
}
ARREARS_MODELS: tuple[str, ...] = tuple(ARREARS_TRAINERS)


def arrears_candidates(only: Sequence[str] | None = None) -> list[_Trainer]:
    """The model families to compare (all of them, or the ones named in ``only``)."""
    names = list(only) if only else list(ARREARS_MODELS)
    unknown = [n for n in names if n not in ARREARS_TRAINERS]
    if unknown:
        raise ValueError(f"modelos desconocidos: {', '.join(unknown)}")
    return [ARREARS_TRAINERS[n]() for n in names]


def _clean(value: Any) -> Any:
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_clean(v) for v in value]
    return value


class JoblibArrearsModelStore:
    """``<root>/arrears_model.joblib`` (the model) and ``arrears_model.json`` (its report)."""

    def __init__(self, root: Path) -> None:
        self._root = root

    @property
    def model_path(self) -> Path:
        return self._root / MODEL_FILE

    @property
    def summary_path(self) -> Path:
        return self._root / SUMMARY_FILE

    def save(self, model: Any, summary: ArrearsTrainingSummary) -> list[str]:
        if not isinstance(model, SklearnArrearsModel):
            raise TypeError("se esperaba un SklearnArrearsModel")
        self._root.mkdir(parents=True, exist_ok=True)
        info = _clean(asdict(summary))
        info["model_path"] = str(self.model_path)
        info["training"] = model.info
        model.info = {**model.info, "summary": info}
        joblib.dump(model, self.model_path)
        self.summary_path.write_text(
            json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return [str(self.model_path), str(self.summary_path)]

    def load(self) -> SklearnArrearsModel:
        if not self.model_path.is_file():
            raise ArrearsModelNotFoundError(str(self.model_path))
        model = joblib.load(self.model_path)
        if not isinstance(model, SklearnArrearsModel):
            raise TypeError(f"{self.model_path} no es un modelo de atraso")
        return model
