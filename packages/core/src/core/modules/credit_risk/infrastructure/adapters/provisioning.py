"""Vectorized SBS provisioning: the domain tables applied to many balances at once."""

import numpy as np
from numpy.typing import NDArray

from core.modules.credit_risk.domain.sbs import (
    ARREARS_BUCKETS,
    N_BUCKETS,
    CreditType,
    ProvisionPolicy,
    bucket_rates,
    category_of_bucket,
)

CREDIT_TYPES: tuple[CreditType, ...] = tuple(CreditType)
TYPE_INDEX: dict[str, int] = {k.value: i for i, k in enumerate(CREDIT_TYPES)}
BUCKET_EDGES = np.array([b.low for b in ARREARS_BUCKETS[1:]], dtype=np.int64)


def buckets_of(days: NDArray[np.int64]) -> NDArray[np.int64]:
    """Arrears bucket of each number of days (same cuts as ``domain.sbs.bucket_of``)."""
    return np.asarray(np.searchsorted(BUCKET_EDGES, days, side="right"), dtype=np.int64)


def rate_table(policy: ProvisionPolicy) -> NDArray[np.float64]:
    """``rates[type, eligible_payroll, pledge, bucket, part]``."""
    table = np.zeros((len(CREDIT_TYPES), 2, 2, N_BUCKETS, 4))
    for t, kind in enumerate(CREDIT_TYPES):
        for e in (0, 1):
            for p in (0, 1):
                table[t, e, p] = bucket_rates(
                    kind, eligible_payroll=bool(e), pledge=bool(p), policy=policy
                )
    return table


def category_table() -> NDArray[np.int64]:
    """``categories[type, bucket]``."""
    return np.array(
        [[int(category_of_bucket(b, k)) for b in range(N_BUCKETS)] for k in CREDIT_TYPES],
        dtype=np.int64,
    )


def split_parts(
    balance: NDArray[np.float64],
    preferred: NDArray[np.float64],
    fast: NDArray[np.float64],
    self_liquidating: NDArray[np.float64],
) -> NDArray[np.float64]:
    """(n, 4): sin garantía, preferida, muy rápida realización, autoliquidable (most liquid
    first), same rule as ``domain.sbs.split_balance``."""
    left = balance.astype(np.float64).copy()
    auto = np.minimum(left, self_liquidating)
    left -= auto
    quick = np.minimum(left, fast)
    left -= quick
    pref = np.minimum(left, preferred)
    left -= pref
    return np.stack([left, pref, quick, auto], axis=1)


def provisions(
    parts: NDArray[np.float64],
    type_idx: NDArray[np.int64],
    eligible: NDArray[np.int64],
    pledge: NDArray[np.int64],
    bucket: NDArray[np.int64],
    rates: NDArray[np.float64],
) -> NDArray[np.float64]:
    """Required provision of each row in its bucket."""
    return np.asarray(
        (parts * rates[type_idx, eligible, pledge, bucket]).sum(axis=1), dtype=np.float64
    )


def provisions_by_bucket(
    parts: NDArray[np.float64],
    type_idx: NDArray[np.int64],
    eligible: NDArray[np.int64],
    pledge: NDArray[np.int64],
    rates: NDArray[np.float64],
) -> NDArray[np.float64]:
    """(n, 7): the provision each row would require in every bucket."""
    per_bucket = rates[type_idx, eligible, pledge]  # (n, 7, 4)
    return np.asarray(np.einsum("nbp,np->nb", per_bucket, parts), dtype=np.float64)
