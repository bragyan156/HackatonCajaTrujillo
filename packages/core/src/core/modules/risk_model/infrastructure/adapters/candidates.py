"""Candidate models: the paper winners, the proposed models and the no-ML baselines.

Every ML candidate runs a bounded random search (``sklearn.model_selection.ParameterSampler``,
``random_state=42``): fit on train, score PR-AUC (Average Precision) on valid, keep the best.
Test is never seen here.
"""

import math
import time
import warnings
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray

from core.modules.risk_model.application.ports import FitOutcome
from core.modules.risk_model.domain.entities import (
    KIND_BASELINE,
    KIND_PAPER,
    KIND_PROPOSED,
    CandidateInfo,
    ExperimentData,
)
from core.modules.risk_model.domain.metrics import average_precision

SEED = 42
Params = dict[str, Any]
Builder = Callable[[Params, "TrainingContext"], Any]


# --- fitted models -----------------------------------------------------------------------


@dataclass(slots=True)
class EstimatorScorer:
    """Wraps any estimator with ``predict_proba``; the score is P(class 1)."""

    estimator: Any
    probabilistic: bool = True

    def predict_score(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        proba = np.asarray(self.estimator.predict_proba(x), dtype=np.float64)
        return proba[:, 1] if proba.ndim == 2 else proba.ravel()

    def artifact(self) -> object:
        return self.estimator


@dataclass(frozen=True, slots=True)
class ColumnRule:
    """A baseline that scores each row with one input column (picklable)."""

    feature: str
    index: int
    probabilistic: bool

    def predict_score(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        return np.asarray(x[:, self.index], dtype=np.float64)

    def predict_proba(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        p = np.clip(self.predict_score(x), 0.0, 1.0)
        return np.column_stack([1 - p, p])

    def artifact(self) -> object:
        return self


# --- helpers -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TrainingContext:
    """What a builder may need: class balance and the features (no valid or test labels)."""

    positives: int
    negatives: int
    features: tuple[str, ...]

    @property
    def neg_pos_ratio(self) -> float:
        return self.negatives / max(self.positives, 1)


def stratified_subsample(
    y: NDArray[np.int64], max_rows: int, seed: int = SEED
) -> NDArray[np.int64]:
    """Row indices of a stratified sample of ``max_rows`` (all rows when there are fewer)."""
    if y.size <= max_rows:
        return np.arange(y.size)
    rng = np.random.default_rng(seed)
    pos = np.flatnonzero(y == 1)
    neg = np.flatnonzero(y == 0)
    n_pos = round(max_rows * pos.size / y.size)
    chosen = np.concatenate(
        [rng.choice(pos, n_pos, replace=False), rng.choice(neg, max_rows - n_pos, replace=False)]
    )
    return np.sort(chosen)


def _grid_size(space: Mapping[str, Sequence[Any]]) -> int:
    return math.prod(len(v) for v in space.values())


def sample_params(space: Mapping[str, Sequence[Any]], n_trials: int, seed: int) -> list[Params]:
    from sklearn.model_selection import ParameterSampler

    if not space:
        return [{}]
    n = min(n_trials, _grid_size(space))
    return [dict(p) for p in ParameterSampler(dict(space), n_iter=n, random_state=seed)]


def _fmt(params: Params) -> dict[str, str]:
    return {k: str(v) for k, v in sorted(params.items())}


# --- the search candidate ----------------------------------------------------------------


@dataclass(slots=True)
class SearchCandidate:
    """Random search over ``space``; each trial fits on train and is scored on valid."""

    info: CandidateInfo
    build: Builder
    space: Mapping[str, Sequence[Any]]
    n_trials: int
    seed: int = SEED
    max_rows: int | None = None
    notes: tuple[str, ...] = ()
    fixed: Mapping[str, Any] = field(default_factory=dict)

    def fit(self, data: ExperimentData, fitted: Mapping[str, FitOutcome]) -> FitOutcome:
        x, y = data.train.x, data.train.y
        notes = list(self.notes)
        if self.max_rows is not None and y.size > self.max_rows:
            idx = stratified_subsample(y, self.max_rows, self.seed)
            x, y = x[idx], y[idx]
            notes.append(
                f"entrenado con una submuestra estratificada de {y.size:,} filas de train "
                f"(de {data.train.rows:,})"
            )
        context = TrainingContext(int(y.sum()), int(y.size - y.sum()), data.features)
        best: tuple[float, Any, Params, float] | None = None
        started = time.perf_counter()
        trials = sample_params(self.space, self.n_trials, self.seed)
        for params in trials:
            estimator = self.build(params, context)
            t0 = time.perf_counter()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                estimator.fit(x, y)
            seconds = time.perf_counter() - t0
            score = average_precision(
                data.valid.y, EstimatorScorer(estimator).predict_score(data.valid.x)
            )
            if best is None or score > best[0]:
                best = (score, estimator, params, seconds)
            else:
                del estimator
        assert best is not None
        _, estimator, params, seconds = best
        return FitOutcome(
            model=EstimatorScorer(estimator),
            best_params=_fmt({**params, **self.fixed}),
            train_seconds=seconds,
            tuning_seconds=time.perf_counter() - started,
            trials=len(trials),
            rows_used=int(y.size),
            notes=tuple(notes),
        )


@dataclass(slots=True)
class BaselineCandidate:
    """No-ML baseline: the score is one column; its threshold is chosen on valid by the service."""

    info: CandidateInfo
    feature: str
    probabilistic: bool

    def fit(self, data: ExperimentData, fitted: Mapping[str, FitOutcome]) -> FitOutcome:
        rule = ColumnRule(self.feature, data.features.index(self.feature), self.probabilistic)
        return FitOutcome(
            model=rule,
            best_params={"columna": self.feature},
            train_seconds=0.0,
            tuning_seconds=0.0,
            trials=0,
            rows_used=0,
        )


@dataclass(slots=True)
class StackingCandidate:
    """RF + XGBoost + LightGBM (their tuned settings) with a logistic meta-model (paper #4)."""

    info: CandidateInfo
    bases: tuple[str, ...]
    meta_space: Mapping[str, Sequence[Any]]
    n_trials: int
    seed: int = SEED
    folds: int = 3

    def fit(self, data: ExperimentData, fitted: Mapping[str, FitOutcome]) -> FitOutcome:
        from sklearn.base import clone
        from sklearn.ensemble import StackingClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import StratifiedKFold

        missing = [b for b in self.bases if b not in fitted]
        if missing:
            raise RuntimeError(f"stacking necesita entrenar antes: {missing}")
        estimators = [(b, clone(fitted[b].model.artifact())) for b in self.bases]

        def build(params: Params, _: TrainingContext) -> Any:
            return StackingClassifier(
                estimators=[(n, clone(e)) for n, e in estimators],
                final_estimator=LogisticRegression(
                    class_weight="balanced", max_iter=1000, **params
                ),
                cv=StratifiedKFold(self.folds, shuffle=True, random_state=self.seed),
                stack_method="predict_proba",
                n_jobs=1,
            )

        search = SearchCandidate(
            info=self.info,
            build=build,
            space=self.meta_space,
            n_trials=self.n_trials,
            seed=self.seed,
            notes=(
                "modelos base con los hiperparámetros ganadores de su propia búsqueda; "
                f"meta-modelo entrenado con predicciones fuera de pliegue ({self.folds} pliegues "
                "estratificados de train)",
            ),
            fixed={"bases": "+".join(self.bases), "meta": "LogisticRegression(balanced)"},
        )
        return search.fit(data, fitted)


@dataclass(slots=True)
class MaxentCandidate:
    """Maxent via elapid on a stratified subsample; falls back to L1 logistic regression."""

    info: CandidateInfo
    space: Mapping[str, Sequence[Any]]
    n_trials: int
    max_rows: int
    seed: int = SEED

    def fit(self, data: ExperimentData, fitted: Mapping[str, FitOutcome]) -> FitOutcome:
        try:
            import elapid
        except ImportError as exc:  # pragma: no cover - elapid is a declared dependency
            return self._fallback(data, fitted, f"elapid no disponible ({exc})")

        def build(params: Params, _: TrainingContext) -> Any:
            p = dict(params)
            p["feature_types"] = list(str(p["feature_types"]).split("+"))
            return elapid.MaxentModel(transform="cloglog", random_state=self.seed, n_cpus=8, **p)

        search = SearchCandidate(
            info=self.info,
            build=build,
            space=self.space,
            n_trials=self.n_trials,
            seed=self.seed,
            max_rows=self.max_rows,
            notes=(
                "elapid MaxentModel (presencia = emergencia, fondo = sin emergencia), "
                "salida cloglog",
            ),
        )
        try:
            return search.fit(data, fitted)
        except Exception as exc:  # pragma: no cover - only when elapid fails on the data
            return self._fallback(data, fitted, f"elapid falló: {exc}")

    def _fallback(
        self, data: ExperimentData, fitted: Mapping[str, FitOutcome], why: str
    ) -> FitOutcome:
        search = SearchCandidate(
            info=self.info,
            build=_l1_logistic,
            space={"C": [0.01, 0.1, 1.0]},
            n_trials=self.n_trials,
            seed=self.seed,
            max_rows=self.max_rows,
            notes=(f"{why}; aproximado con regresión logística L1 (formulación equivalente)",),
        )
        return search.fit(data, fitted)


# --- builders ----------------------------------------------------------------------------


def _random_forest(p: Params, _: TrainingContext) -> Any:
    from sklearn.ensemble import RandomForestClassifier

    return RandomForestClassifier(n_jobs=-1, random_state=SEED, **p)


def _xgboost(p: Params, ctx: TrainingContext) -> Any:
    from xgboost import XGBClassifier

    return XGBClassifier(
        tree_method="hist",
        scale_pos_weight=ctx.neg_pos_ratio,
        eval_metric="aucpr",
        n_jobs=-1,
        random_state=SEED,
        **p,
    )


def _lightgbm(p: Params, ctx: TrainingContext) -> Any:
    from lightgbm import LGBMClassifier

    return LGBMClassifier(
        scale_pos_weight=ctx.neg_pos_ratio,
        subsample_freq=1,
        n_jobs=-1,
        random_state=SEED,
        verbose=-1,
        **p,
    )


def _catboost(p: Params, _: TrainingContext) -> Any:
    from catboost import CatBoostClassifier

    return CatBoostClassifier(
        auto_class_weights="Balanced",
        random_seed=SEED,
        thread_count=-1,
        verbose=0,
        allow_writing_files=False,
        **p,
    )


def _balanced_rf(p: Params, _: TrainingContext) -> Any:
    from imblearn.ensemble import BalancedRandomForestClassifier

    return BalancedRandomForestClassifier(
        sampling_strategy="all",
        replacement=True,
        bootstrap=False,
        n_jobs=-1,
        random_state=SEED,
        **p,
    )


def _hist_gb(p: Params, _: TrainingContext) -> Any:
    from sklearn.ensemble import HistGradientBoostingClassifier

    return HistGradientBoostingClassifier(
        class_weight="balanced", early_stopping=False, random_state=SEED, **p
    )


def _logistic(p: Params, _: TrainingContext) -> Any:
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    return make_pipeline(
        StandardScaler(),
        LogisticRegression(class_weight="balanced", max_iter=2000, random_state=SEED, **p),
    )


def _knn(p: Params, ctx: TrainingContext) -> Any:
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    params = dict(p)
    # k can never exceed the training rows (only matters on tiny datasets)
    params["n_neighbors"] = min(int(params["n_neighbors"]), ctx.positives + ctx.negatives)
    # 52 dimensions make KD/ball trees no faster than brute force; brute uses every core.
    return make_pipeline(
        StandardScaler(), KNeighborsClassifier(algorithm="brute", n_jobs=-1, **params)
    )


def _l1_logistic(p: Params, _: TrainingContext) -> Any:
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    return make_pipeline(
        StandardScaler(),
        LogisticRegression(
            l1_ratio=1.0,
            solver="liblinear",
            class_weight="balanced",
            max_iter=2000,
            random_state=SEED,
            **p,
        ),
    )


# --- the catalogue -----------------------------------------------------------------------

# Per-model trial caps: the global ``max_trials`` can only lower them.
TRIAL_CAPS: dict[str, int] = {
    "random_forest": 10,
    "xgboost": 20,
    "lightgbm": 20,
    "stacking": 1,
    "maxent": 4,
    "catboost": 10,
    "balanced_random_forest": 10,
    "hist_gradient_boosting": 20,
    "logistic_regression": 8,
    "knn": 8,
}


def default_candidates(
    max_trials: int = 20, maxent_rows: int = 50_000, only: Sequence[str] | None = None
) -> list[Any]:
    """Every candidate, in run order (stacking after its three bases)."""

    def n(name: str) -> int:
        return max(1, min(max_trials, TRIAL_CAPS[name]))

    candidates: list[Any] = [
        SearchCandidate(
            CandidateInfo(
                "random_forest",
                "Random Forest",
                KIND_PAPER,
                "papers #1, #5, #8, #9",
                "class_weight (balanced / balanced_subsample)",
            ),
            _random_forest,
            {
                "n_estimators": [200, 300],
                "max_depth": [None, 16, 24],
                "min_samples_leaf": [3, 10, 30],
                "max_features": ["sqrt", 0.3],
                "max_samples": [0.3, 0.6],
                "class_weight": ["balanced", "balanced_subsample"],
            },
            n("random_forest"),
        ),
        SearchCandidate(
            CandidateInfo(
                "xgboost",
                "XGBoost",
                KIND_PAPER,
                "papers #2, #6",
                "scale_pos_weight = negativos / positivos de train",
            ),
            _xgboost,
            {
                "n_estimators": [200, 400, 700],
                "learning_rate": [0.03, 0.05, 0.1],
                "max_depth": [4, 6, 8],
                "min_child_weight": [1, 5, 20],
                "subsample": [0.7, 0.85, 1.0],
                "colsample_bytree": [0.6, 0.8, 1.0],
                "reg_lambda": [1.0, 5.0],
            },
            n("xgboost"),
            fixed={"scale_pos_weight": "neg/pos"},
        ),
        SearchCandidate(
            CandidateInfo(
                "lightgbm",
                "LightGBM",
                KIND_PAPER,
                "paper #3",
                "scale_pos_weight = negativos / positivos de train",
            ),
            _lightgbm,
            {
                "n_estimators": [200, 400, 700],
                "learning_rate": [0.03, 0.05, 0.1],
                "num_leaves": [31, 63, 127],
                "min_child_samples": [20, 50, 200],
                "subsample": [0.7, 0.85, 1.0],
                "colsample_bytree": [0.6, 0.8, 1.0],
                "reg_lambda": [0.0, 1.0, 5.0],
            },
            n("lightgbm"),
            fixed={"scale_pos_weight": "neg/pos"},
        ),
        StackingCandidate(
            CandidateInfo(
                "stacking",
                "Stacking (RF + XGB + LGBM → logística)",
                KIND_PAPER,
                "paper #4",
                "el de cada base + class_weight=balanced en el meta-modelo",
            ),
            bases=("random_forest", "xgboost", "lightgbm"),
            meta_space={"C": [1.0]},
            n_trials=n("stacking"),
        ),
        MaxentCandidate(
            CandidateInfo(
                "maxent",
                "Maxent (elapid)",
                KIND_PAPER,
                "paper #7",
                "class_weights (peso presencia/fondo de elapid)",
            ),
            space={
                "feature_types": ["linear+hinge", "linear+quadratic+hinge"],
                "beta_multiplier": [1.0, 2.0],
                "class_weights": ["balanced", 100],
            },
            n_trials=n("maxent"),
            max_rows=maxent_rows,
        ),
        SearchCandidate(
            CandidateInfo(
                "catboost",
                "CatBoost",
                KIND_PROPOSED,
                "propuesto",
                "auto_class_weights = Balanced",
            ),
            _catboost,
            {
                "iterations": [300, 600],
                "depth": [4, 6, 8],
                "learning_rate": [0.05, 0.1],
                "l2_leaf_reg": [1.0, 3.0, 10.0],
            },
            n("catboost"),
            fixed={"auto_class_weights": "Balanced"},
        ),
        SearchCandidate(
            CandidateInfo(
                "balanced_random_forest",
                "Balanced Random Forest",
                KIND_PROPOSED,
                "propuesto",
                "submuestreo de la clase mayoritaria en cada árbol (sampling_strategy=all)",
            ),
            _balanced_rf,
            {
                "n_estimators": [200, 400],
                "max_depth": [None, 12, 20],
                "min_samples_leaf": [1, 5, 20],
                "max_features": ["sqrt", 0.3],
            },
            n("balanced_random_forest"),
        ),
        SearchCandidate(
            CandidateInfo(
                "hist_gradient_boosting",
                "HistGradientBoosting",
                KIND_PROPOSED,
                "propuesto",
                "class_weight = balanced",
            ),
            _hist_gb,
            {
                "learning_rate": [0.03, 0.05, 0.1],
                "max_iter": [200, 400, 700],
                "max_leaf_nodes": [31, 63, 127],
                "min_samples_leaf": [20, 100, 300],
                "l2_regularization": [0.0, 1.0],
            },
            n("hist_gradient_boosting"),
            fixed={"class_weight": "balanced"},
        ),
        SearchCandidate(
            CandidateInfo(
                "logistic_regression",
                "Regresión logística",
                KIND_PROPOSED,
                "propuesto (referencia)",
                "class_weight = balanced; variables estandarizadas",
            ),
            _logistic,
            {"C": [0.001, 0.01, 0.1, 1.0, 10.0]},
            n("logistic_regression"),
            fixed={"class_weight": "balanced", "scaler": "StandardScaler"},
        ),
        SearchCandidate(
            CandidateInfo(
                "knn",
                "KNN (k vecinos)",
                KIND_PROPOSED,
                "pedido (probado en el paper #9, no ganó)",
                "sin pesos de clase (KNN no los admite); lo compensa el umbral elegido en valid",
            ),
            _knn,
            {"n_neighbors": [15, 25, 50, 100, 200], "weights": ["uniform", "distance"]},
            n("knn"),
            fixed={"scaler": "StandardScaler", "algorithm": "brute"},
        ),
        BaselineCandidate(
            CandidateInfo(
                "persistencia",
                "Persistencia (emerg_lag1)",
                KIND_BASELINE,
                "línea base",
                "no aplica",
            ),
            "emerg_lag1",
            probabilistic=True,
        ),
        BaselineCandidate(
            CandidateInfo(
                "climatologia",
                "Climatología (emerg_hist_tasa)",
                KIND_BASELINE,
                "línea base",
                "no aplica",
            ),
            "emerg_hist_tasa",
            probabilistic=True,
        ),
        BaselineCandidate(
            CandidateInfo(
                "regla_lluvia",
                "Regla de lluvia (lluvia_ratio_clim > umbral)",
                KIND_BASELINE,
                "línea base",
                "no aplica (umbral elegido en valid)",
            ),
            "lluvia_ratio_clim",
            probabilistic=False,
        ),
    ]
    if only:
        wanted = set(only)
        unknown = wanted - {c.info.name for c in candidates}
        if unknown:
            raise ValueError(f"modelos desconocidos: {sorted(unknown)}")
        if "stacking" in wanted:
            wanted |= {"random_forest", "xgboost", "lightgbm"}
        candidates = [c for c in candidates if c.info.name in wanted]
    return candidates


def candidate_names() -> list[str]:
    return [c.info.name for c in default_candidates()]


FORECAST_ML_MODELS: tuple[str, ...] = (
    "catboost",
    "lightgbm",
    "xgboost",
    "hist_gradient_boosting",
    "logistic_regression",
)


def forecast_candidates(max_trials: int = 8, only: Sequence[str] | None = None) -> list[Any]:
    """The five best nowcast families plus forecast baselines (no data of the target month).

    ``only`` keeps just those ML families (the baselines always run).
    """
    families = [m for m in FORECAST_ML_MODELS if only is None or m in only]
    if not families:
        raise ValueError(f"ninguna familia válida en {only}; opciones: {FORECAST_ML_MODELS}")
    candidates = default_candidates(max_trials=max_trials, only=families)
    candidates += [
        BaselineCandidate(
            CandidateInfo(
                "persistencia",
                "Persistencia (¿hubo emergencia en el último mes conocido?)",
                KIND_BASELINE,
                "línea base",
                "no aplica",
            ),
            "ult_emergencia",
            probabilistic=True,
        ),
        BaselineCandidate(
            CandidateInfo(
                "climatologia",
                "Climatología (tasa histórica del distrito)",
                KIND_BASELINE,
                "línea base",
                "no aplica",
            ),
            "emerg_hist_tasa_conocida",
            probabilistic=True,
        ),
        BaselineCandidate(
            CandidateInfo(
                "mismo_mes",
                "Mismo mes (años con emergencia en ese mes)",
                KIND_BASELINE,
                "línea base",
                "no aplica (umbral elegido en valid)",
            ),
            "emerg_mismo_mes_hist",
            probabilistic=False,
        ),
    ]
    return candidates
