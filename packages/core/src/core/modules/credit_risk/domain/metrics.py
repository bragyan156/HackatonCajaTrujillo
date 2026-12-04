"""Scores of the arrears model: bucket probabilities against the bucket that happened."""

from collections.abc import Callable, Mapping, Sequence

import numpy as np
from numpy.typing import NDArray

from core.modules.credit_risk.domain.entities import ArrearsMetrics, ArrearsSplit, GroupImportance
from core.modules.credit_risk.domain.features import MAX_WINDOW
from core.modules.credit_risk.domain.sbs import (
    N_BUCKETS,
    RiskCategory,
    category_of_bucket,
    credit_type,
)

EPS = 1e-12


def bucket_category_matrix(credit_types: Sequence[str]) -> NDArray[np.int64]:
    """``out[i, b]`` = category of bucket ``b`` for the credit type of row ``i``."""
    table = {
        kind: [int(category_of_bucket(b, credit_type(kind))) for b in range(N_BUCKETS)]
        for kind in set(credit_types)
    }
    return np.array([table[k] for k in credit_types], dtype=np.int64).reshape(-1, N_BUCKETS)


def roc_auc(y: NDArray[np.int64], score: NDArray[np.float64]) -> float:
    """Mann-Whitney AUC (ties count half); NaN when only one class is present."""
    y = np.asarray(y)
    pos = int(y.sum())
    neg = int(y.size - pos)
    if pos == 0 or neg == 0:
        return float("nan")
    _, inverse, counts = np.unique(score, return_inverse=True, return_counts=True)
    group_rank = np.cumsum(counts) - (counts - 1) / 2  # average 1-based rank of each value
    ranks = group_rank[inverse.ravel()]
    return float((ranks[y == 1].sum() - pos * (pos + 1) / 2) / (pos * neg))


def arrears_metrics(split: ArrearsSplit, proba: NDArray[np.float64]) -> ArrearsMetrics:
    if proba.shape != (split.rows, N_BUCKETS):
        raise ValueError(f"se esperaban probabilidades de forma ({split.rows}, {N_BUCKETS})")
    rows = np.arange(split.rows)
    y = split.y
    log_loss = float(-np.mean(np.log(np.clip(proba[rows, y], EPS, 1.0))))
    predicted = proba.argmax(axis=1)
    categories = bucket_category_matrix(split.credit_type)
    true_cat = categories[rows, y]
    current_cat = categories[rows, split.current_bucket]
    # most likely category (summing the buckets of each category)
    cat_proba = np.zeros((split.rows, len(RiskCategory)))
    for b in range(N_BUCKETS):
        np.add.at(cat_proba, (rows, categories[:, b]), proba[:, b])
    predicted_cat = cat_proba.argmax(axis=1)
    worse = (categories > int(RiskCategory.NORMAL)).astype(np.float64)
    p_worse = (proba * worse).sum(axis=1)
    normal_now = current_cat == int(RiskCategory.NORMAL)
    deteriorated = (true_cat > int(RiskCategory.NORMAL)) & normal_now
    n_normal = int(normal_now.sum())
    n_det = int(deteriorated.sum())
    return ArrearsMetrics(
        rows=split.rows,
        log_loss=log_loss,
        bucket_accuracy=float(np.mean(predicted == y)),
        category_accuracy=float(np.mean(predicted_cat == true_cat)),
        deterioration_rate=n_det / n_normal if n_normal else 0.0,
        deterioration_recall=float(np.mean(p_worse[deteriorated] >= 0.5)) if n_det else 0.0,
        deterioration_auc=roc_auc(deteriorated[normal_now].astype(np.int64), p_worse[normal_now]),
        expected_provision=float((proba * split.provision_by_bucket).sum()),
        realized_provision=float(split.realized_provision.sum()),
    )


class TransitionBaseline:
    """P(bucket at t + h | bucket at t, h), counted on train with add-one smoothing.

    The reference the model must beat: it knows where each credit is today and how credits
    usually move, but nothing about the client, the debt or the climate.
    """

    def __init__(self, train: ArrearsSplit) -> None:
        counts = np.ones((MAX_WINDOW + 1, N_BUCKETS, N_BUCKETS), dtype=np.float64)
        np.add.at(counts, (train.horizon, train.current_bucket, train.y), 1.0)
        self._table = counts / counts.sum(axis=2, keepdims=True)

    def predict_proba(self, split: ArrearsSplit) -> NDArray[np.float64]:
        return np.asarray(self._table[split.horizon, split.current_bucket], dtype=np.float64)


def subset(split: ArrearsSplit, mask: NDArray[np.bool_]) -> ArrearsSplit:
    idx = np.flatnonzero(mask)
    pick = idx.tolist()
    return ArrearsSplit(
        x=split.x[idx],
        y=split.y[idx],
        horizon=split.horizon[idx],
        current_bucket=split.current_bucket[idx],
        issue_period=tuple(split.issue_period[i] for i in pick),
        ubigeo=tuple(split.ubigeo[i] for i in pick),
        credit_type=tuple(split.credit_type[i] for i in pick),
        rubro=tuple(split.rubro[i] for i in pick),
        provision_by_bucket=split.provision_by_bucket[idx],
        realized_provision=split.realized_provision[idx],
        constituted=split.constituted[idx],
    )


def log_loss(y: NDArray[np.int64], proba: NDArray[np.float64]) -> float:
    return float(-np.mean(np.log(np.clip(proba[np.arange(y.size), y], EPS, 1.0))))


def month_number(period: str) -> int:
    """``"YYYY-MM"`` -> months since year 0, so periods can be compared and subtracted."""
    year, month = period.split("-")
    return int(year) * 12 + int(month) - 1


def split_validation(split: ArrearsSplit, valid_from: str) -> tuple[ArrearsSplit, ArrearsSplit]:
    """``(fit, valid)``: rows whose target month (issue + horizon) is before ``valid_from``,
    and rows issued from ``valid_from`` on. No target of ``fit`` is seen by ``valid``."""
    start = month_number(valid_from)
    issue = np.array([month_number(p) for p in split.issue_period], dtype=np.int64)
    fit = subset(split, issue + split.horizon < start)
    valid = subset(split, issue >= start)
    return fit, valid


def permutation_importances(
    predict: Callable[[NDArray[np.float64]], NDArray[np.float64]],
    features: Sequence[str],
    split: ArrearsSplit,
    groups: Mapping[str, Sequence[str]],
    seed: int,
) -> list[GroupImportance]:
    """Increase in log loss when the columns of a group are shuffled together (rows keep
    everything else), one entry per group."""
    rng = np.random.default_rng(seed)
    reference = log_loss(split.y, predict(split.x))
    out = []
    for group, names in groups.items():
        columns = [list(features).index(n) for n in names if n in features]
        if not columns:
            continue
        x = split.x.copy()
        order = rng.permutation(split.rows)
        x[:, columns] = x[order][:, columns]
        out.append(
            GroupImportance(
                group=group,
                features=tuple(names),
                log_loss_increase=log_loss(split.y, predict(x)) - reference,
            )
        )
    return out
