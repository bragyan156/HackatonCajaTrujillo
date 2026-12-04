"""Climate state of a district for one month and for a window of months.

The monthly probability comes from the rain-emergency forecast (one calibrated model per
horizon, each with its alert threshold and usual rate). The state adds a "crítico" level on
top of the forecast's alto / medio / bajo.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import IntEnum

CRITICAL_PROBABILITY = 0.70


class ClimateState(IntEnum):
    """Ordered from calm to worst, so ``max`` gives the worst state."""

    BAJO = 0
    MEDIO = 1
    ALTO = 2
    CRITICO = 3

    @property
    def label(self) -> str:
        return STATE_LABELS[self]


STATE_LABELS: dict[ClimateState, str] = {
    ClimateState.BAJO: "bajo",
    ClimateState.MEDIO: "medio",
    ClimateState.ALTO: "alto",
    ClimateState.CRITICO: "critico",
}


@dataclass(frozen=True, slots=True)
class HorizonRule:
    """Decision rule of the forecast model of one horizon."""

    horizon: int
    alert_threshold: float
    base_rate: float


def climate_state(
    probability: float, rule: HorizonRule, critical: float = CRITICAL_PROBABILITY
) -> ClimateState:
    if math.isnan(probability):
        raise ValueError("probabilidad NaN")
    if probability >= max(critical, rule.alert_threshold):
        return ClimateState.CRITICO
    if probability >= rule.alert_threshold:
        return ClimateState.ALTO
    if probability >= rule.base_rate:
        return ClimateState.MEDIO
    return ClimateState.BAJO


def probability_any(probabilities: Sequence[float]) -> float:
    """P(at least one month with an emergency), treating months as independent."""
    none = 1.0
    for p in probabilities:
        none *= 1.0 - p
    return 1.0 - none


@dataclass(frozen=True, slots=True)
class WindowClimate:
    probability_max: float
    probability_any: float
    peak_horizon: int
    state: ClimateState
    alert_months: int


def window_climate(
    probabilities: Sequence[float],
    rules: Sequence[HorizonRule],
    critical: float = CRITICAL_PROBABILITY,
) -> WindowClimate:
    """Climate of the months 1..N (``probabilities[k]`` is the month ``k + 1`` ahead)."""
    if not probabilities or len(probabilities) != len(rules):
        raise ValueError("se espera una probabilidad y una regla por mes de la ventana")
    states = [climate_state(p, r, critical) for p, r in zip(probabilities, rules, strict=True)]
    peak = max(range(len(probabilities)), key=lambda k: probabilities[k])
    return WindowClimate(
        probability_max=float(probabilities[peak]),
        probability_any=probability_any(probabilities),
        peak_horizon=rules[peak].horizon,
        state=max(states),
        alert_months=sum(s >= ClimateState.ALTO for s in states),
    )
