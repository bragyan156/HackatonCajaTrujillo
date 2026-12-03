"""Model selection rule: best PR-AUC on valid; near ties are broken by F1, then MCC.

Accuracy is never used: with ~7 % positives a model that always says "no" scores ~93 %.
"""

import math
from collections.abc import Sequence

from core.modules.risk_model.domain.entities import ModelResult, SelectionDecision
from core.modules.risk_model.domain.errors import NoCandidatesError

# PR-AUC differences at or below this are treated as a tie (noise at the 3rd decimal).
DEFAULT_TIE_TOLERANCE = 0.001


def _key(value: float) -> float:
    return -math.inf if math.isnan(value) else value


def rank_results(results: Sequence[ModelResult]) -> list[ModelResult]:
    """Results ordered by valid PR-AUC, then F1, then MCC (best first)."""
    return sorted(
        results,
        key=lambda r: (_key(r.valid.pr_auc), _key(r.valid.f1), _key(r.valid.mcc)),
        reverse=True,
    )


def select_best(
    results: Sequence[ModelResult], tie_tolerance: float = DEFAULT_TIE_TOLERANCE
) -> SelectionDecision:
    if not results:
        raise NoCandidatesError()
    ranking = rank_results(results)
    top = _key(ranking[0].valid.pr_auc)
    tied = [r for r in ranking if top - _key(r.valid.pr_auc) <= tie_tolerance]
    winner = max(tied, key=lambda r: (_key(r.valid.f1), _key(r.valid.mcc)))
    if len(tied) == 1:
        reason = f"mayor PR-AUC en valid ({winner.valid.pr_auc:.4f})"
    else:
        others = ", ".join(r.name for r in tied if r is not winner)
        reason = (
            f"empate en PR-AUC de valid (diferencia <= {tie_tolerance}) con {others}; "
            f"gana por F1 ({winner.valid.f1:.4f}) y MCC ({winner.valid.mcc:.4f})"
        )
    order = [winner.name] + [r.name for r in ranking if r is not winner]
    return SelectionDecision(winner=winner.name, reason=reason, ranking=tuple(order))
