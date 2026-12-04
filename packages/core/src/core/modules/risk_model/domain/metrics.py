"""Classification metrics as pure numpy functions (no sklearn).

Definitions follow scikit-learn so the numbers are comparable with the literature:
ROC-AUC is the trapezoid area of the ROC curve (ties count half), PR-AUC is Average Precision
(step-wise sum, no interpolation), log loss clips probabilities to ``[eps, 1 - eps]``.
A score ``s`` is a positive prediction when ``s >= threshold``.
"""

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from core.modules.risk_model.domain.errors import InvalidMetricInputError

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]


def _as_arrays(y_true: ArrayLike, y_score: ArrayLike) -> tuple[IntArray, FloatArray]:
    y = np.asarray(y_true).astype(np.int64).ravel()
    s = np.asarray(y_score, dtype=np.float64).ravel()
    if y.shape != s.shape:
        raise InvalidMetricInputError(f"y_true ({y.size}) y y_score ({s.size}) difieren en tamaño")
    if y.size == 0:
        raise InvalidMetricInputError("no hay filas para evaluar")
    if not np.isin(y, (0, 1)).all():
        raise InvalidMetricInputError("y_true debe contener solo 0 y 1")
    if not np.isfinite(s).all():
        raise InvalidMetricInputError("y_score contiene NaN o infinitos")
    return y, s


def _ranked_counts(y: IntArray, s: FloatArray) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Cumulative TP and FP at each distinct score, from the highest score down."""
    order = np.argsort(-s, kind="mergesort")
    s_sorted = s[order]
    y_sorted = y[order]
    # last index of each run of equal scores
    distinct = np.flatnonzero(np.diff(s_sorted)) if s_sorted.size > 1 else np.array([], int)
    ends = np.concatenate([distinct, [s_sorted.size - 1]])
    tps = np.cumsum(y_sorted)[ends].astype(np.float64)
    fps = (ends + 1 - tps).astype(np.float64)
    return tps, fps, s_sorted[ends]


@dataclass(frozen=True, slots=True)
class ConfusionCounts:
    tp: int
    fp: int
    tn: int
    fn: int

    @property
    def total(self) -> int:
        return self.tp + self.fp + self.tn + self.fn


def confusion_counts(y_true: ArrayLike, y_score: ArrayLike, threshold: float) -> ConfusionCounts:
    y, s = _as_arrays(y_true, y_score)
    pred = s >= threshold
    tp = int(np.sum(pred & (y == 1)))
    fp = int(np.sum(pred & (y == 0)))
    fn = int(np.sum(~pred & (y == 1)))
    tn = int(np.sum(~pred & (y == 0)))
    return ConfusionCounts(tp=tp, fp=fp, tn=tn, fn=fn)


def _ratio(num: float, den: float) -> float:
    return num / den if den else 0.0


def roc_auc(y_true: ArrayLike, y_score: ArrayLike) -> float:
    """Area under the ROC curve; NaN when only one class is present."""
    y, s = _as_arrays(y_true, y_score)
    pos = int(y.sum())
    neg = y.size - pos
    if pos == 0 or neg == 0:
        return math.nan
    tps, fps, _ = _ranked_counts(y, s)
    tpr = np.concatenate([[0.0], tps / pos])
    fpr = np.concatenate([[0.0], fps / neg])
    return float(np.trapezoid(tpr, fpr))


def average_precision(y_true: ArrayLike, y_score: ArrayLike) -> float:
    """PR-AUC as Average Precision: sum over thresholds of (R_n - R_(n-1)) * P_n."""
    y, s = _as_arrays(y_true, y_score)
    pos = int(y.sum())
    if pos == 0:
        return math.nan
    tps, fps, _ = _ranked_counts(y, s)
    precision = tps / (tps + fps)
    recall = tps / pos
    recall_steps = np.diff(np.concatenate([[0.0], recall]))
    return float(np.sum(recall_steps * precision))


def brier_score(y_true: ArrayLike, y_prob: ArrayLike) -> float:
    y, p = _as_arrays(y_true, y_prob)
    return float(np.mean((p - y) ** 2))


def log_loss(y_true: ArrayLike, y_prob: ArrayLike) -> float:
    y, p = _as_arrays(y_true, y_prob)
    eps = float(np.finfo(np.float64).eps)
    p = np.clip(p, eps, 1 - eps)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def best_f1_threshold(y_true: ArrayLike, y_score: ArrayLike) -> float:
    """The distinct score that maximizes F1 when used as ``score >= threshold``.

    Ties keep the highest threshold (fewest alarms). With no positives returns +inf
    (never alarm), which is the F1-optimal choice there.
    """
    y, s = _as_arrays(y_true, y_score)
    pos = int(y.sum())
    if pos == 0:
        return math.inf
    tps, fps, thresholds = _ranked_counts(y, s)
    f1 = 2 * tps / (tps + fps + pos)
    return float(thresholds[int(np.argmax(f1))])


@dataclass(frozen=True, slots=True)
class MetricSet:
    """Every metric of one model on one partition. NaN marks an undefined value."""

    rows: int
    positives: int
    roc_auc: float
    pr_auc: float
    accuracy: float
    balanced_accuracy: float
    precision: float
    recall: float
    specificity: float
    f1: float
    cohen_kappa: float
    mcc: float
    csi: float
    brier: float
    log_loss: float
    threshold: float

    def as_dict(self) -> dict[str, float | int]:
        return {name: getattr(self, name) for name in METRIC_NAMES}


METRIC_NAMES: tuple[str, ...] = (
    "rows",
    "positives",
    "roc_auc",
    "pr_auc",
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall",
    "specificity",
    "f1",
    "cohen_kappa",
    "mcc",
    "csi",
    "brier",
    "log_loss",
    "threshold",
)


def threshold_metrics(c: ConfusionCounts) -> dict[str, float]:
    """Metrics that only depend on the confusion matrix."""
    n = c.total
    precision = _ratio(c.tp, c.tp + c.fp)
    recall = _ratio(c.tp, c.tp + c.fn)
    specificity = _ratio(c.tn, c.tn + c.fp)
    accuracy = _ratio(c.tp + c.tn, n)
    f1 = _ratio(2 * c.tp, 2 * c.tp + c.fp + c.fn)
    p_yes = _ratio((c.tp + c.fp) * (c.tp + c.fn), n * n)
    p_no = _ratio((c.tn + c.fn) * (c.tn + c.fp), n * n)
    expected = p_yes + p_no
    kappa = _ratio(accuracy - expected, 1 - expected)
    mcc_den = math.sqrt(
        float(c.tp + c.fp) * float(c.tp + c.fn) * float(c.tn + c.fp) * float(c.tn + c.fn)
    )
    mcc = _ratio(float(c.tp) * c.tn - float(c.fp) * c.fn, mcc_den)
    return {
        "accuracy": accuracy,
        "balanced_accuracy": (recall + specificity) / 2,
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1": f1,
        "cohen_kappa": kappa,
        "mcc": mcc,
        "csi": _ratio(c.tp, c.tp + c.fp + c.fn),
    }


def compute_metrics(
    y_true: ArrayLike, y_score: ArrayLike, threshold: float, *, probabilistic: bool = True
) -> MetricSet:
    """All metrics at ``threshold``; Brier and log loss are NaN for non-probability scores."""
    y, s = _as_arrays(y_true, y_score)
    counts = confusion_counts(y, s, threshold)
    is_prob = probabilistic and bool(np.all((s >= 0) & (s <= 1)))
    return MetricSet(
        rows=int(y.size),
        positives=int(y.sum()),
        roc_auc=roc_auc(y, s),
        pr_auc=average_precision(y, s),
        brier=brier_score(y, s) if is_prob else math.nan,
        log_loss=log_loss(y, s) if is_prob else math.nan,
        threshold=float(threshold),
        **threshold_metrics(counts),
    )


@dataclass(frozen=True, slots=True)
class CalibrationBin:
    lower: float
    upper: float
    rows: int
    mean_predicted: float
    observed_rate: float


def calibration_bins(
    y_true: ArrayLike, y_prob: ArrayLike, n_bins: int = 10
) -> list[CalibrationBin]:
    """Reliability curve on ``n_bins`` equal-width bins of [0, 1]; empty bins are skipped."""
    y, p = _as_arrays(y_true, y_prob)
    if n_bins < 1:
        raise InvalidMetricInputError("n_bins debe ser >= 1")
    p = np.clip(p, 0.0, 1.0)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    # same binning as sklearn.calibration.calibration_curve(strategy="uniform")
    index = np.searchsorted(edges[1:-1], p)
    out: list[CalibrationBin] = []
    for b in range(n_bins):
        mask = index == b
        rows = int(mask.sum())
        if rows == 0:
            continue
        out.append(
            CalibrationBin(
                lower=float(edges[b]),
                upper=float(edges[b + 1]),
                rows=rows,
                mean_predicted=float(p[mask].mean()),
                observed_rate=float(y[mask].mean()),
            )
        )
    return out
