"""Mean |SHAP| per feature: TreeExplainer for boosting models, a permutation explainer otherwise."""

from collections.abc import Sequence
from typing import Any

import numpy as np
from numpy.typing import NDArray

from core.modules.risk_model.application.ports import FittedModelPort
from core.modules.risk_model.domain.entities import FeatureImportance

SEED = 42


def _positive_class(values: Any) -> NDArray[np.float64]:
    """SHAP values of the positive class as (rows, features), whatever shape shap returned."""
    if isinstance(values, list):
        values = values[-1]
    arr = np.asarray(getattr(values, "values", values), dtype=np.float64)
    if arr.ndim == 3:
        arr = arr[:, :, -1]
    return arr


# Boosting models have shallow trees, so exact TreeSHAP is fast. Deep forests (RF, BRF trained
# on ~385k rows) make TreeSHAP very slow, so they go through the permutation explainer.
TREE_SHAP_MODELS = frozenset(
    {"XGBClassifier", "LGBMClassifier", "CatBoostClassifier", "HistGradientBoostingClassifier"}
)


def _tree_model(artifact: object) -> object | None:
    """The estimator TreeExplainer should read, or None."""
    return artifact if type(artifact).__name__ in TREE_SHAP_MODELS else None


class ShapExplainer:
    def __init__(
        self, permutation_rows: int = 200, background_rows: int = 50, permutations: int = 2
    ) -> None:
        self._permutation_rows = permutation_rows
        self._background_rows = background_rows
        self._permutations = permutations

    def importances(
        self, model: FittedModelPort, x: NDArray[np.float64], features: Sequence[str]
    ) -> list[FeatureImportance]:
        import shap

        tree = _tree_model(model.artifact())
        values: NDArray[np.float64] | None = None
        method = f"TreeExplainer ({x.shape[0]} filas de test)"
        if tree is not None:
            try:
                explainer = shap.TreeExplainer(tree)
                values = _positive_class(explainer.shap_values(x, check_additivity=False))
            except Exception:
                values = None
        if values is None:
            rng = np.random.default_rng(SEED)
            rows = min(self._permutation_rows, x.shape[0])
            sample = x[rng.choice(x.shape[0], size=rows, replace=False)]
            background = sample[: min(self._background_rows, rows)]
            explainer = shap.PermutationExplainer(
                model.predict_score, shap.maskers.Independent(background), seed=SEED
            )
            # each permutation costs 2 * features + 1 model calls over the background rows
            max_evals = self._permutations * (2 * x.shape[1] + 1)
            values = _positive_class(explainer(sample, max_evals=max_evals, silent=True))
            method = (
                f"PermutationExplainer ({rows} filas de test, fondo de {len(background)}, "
                f"{self._permutations} permutaciones)"
            )
        mean_abs = np.abs(values).mean(axis=0)
        return [
            FeatureImportance(feature=f, mean_abs_shap=float(v), method=method)
            for f, v in zip(features, mean_abs, strict=True)
        ]
