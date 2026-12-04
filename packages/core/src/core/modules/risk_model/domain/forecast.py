"""Forecast rules: predict month ``t`` with only what is known when month ``t - h`` closes.

``h`` (the horizon) is how many months ahead the forecast is issued. At the close of ``t - h``:

- rain (SENAMHI) and emergencies (INDECI) are known up to ``t - h``;
- the ICEN is known up to ``t - h - 2`` (it is a 3-month centred mean published after the fact);
- the calendar, the 1991-2020 rain normal and the district attributes of ``t`` are known in advance.

Pure Python: no polars, sklearn or I/O.
"""

import math
from dataclasses import dataclass

from core.modules.risk_model.domain.errors import RiskModelError

MAX_HORIZON = 6
HORIZONS: tuple[int, ...] = tuple(range(1, MAX_HORIZON + 1))

# Known in advance for the target month itself.
CALENDAR_FEATURES: tuple[str, ...] = ("mes", "mes_sin", "mes_cos")
CLIMATE_FEATURES: tuple[str, ...] = ("lluvia_clim_mm", "lluvia_anual_clim_mm")
# Last observed values (month t - h for rain and emergencies, t - h - 2 for the ICEN).
OBSERVED_FEATURES: tuple[str, ...] = (
    "ult_lluvia_mm",
    "ult_lluvia_3m_mm",
    "ult_lluvia_anom_mm",
    "ult_lluvia_ratio_clim",
    "ult_icen",
    "ult_icen_previo",
    "ult_nino_costero",
    "ult_emergencia",
    "emerg_prev_12m_conocido",
    "emerg_mismo_mes_hist",
    "emerg_hist_tasa_conocida",
)
# District attributes copied unchanged from the risk dataset (fixed over time).
STATIC_FEATURES: tuple[str, ...] = (
    "area_km2",
    "poblacion",
    "viviendas",
    "densidad_pob",
    "pobreza_monetaria",
    "eess_total",
    "iiee_total",
    "vias_km",
    "sup_agricola_ha",
    "inund_susc_valor",
    "inund_susc_nivel",
    "inund_puntos_criticos",
    "inund_zonas_criticas",
    "inund_vuln_nivel",
    "inund_riesgo_valor",
    "inund_riesgo_nivel",
    "mm_susc_valor",
    "mm_susc_nivel",
    "mm_zonas_criticas",
    "mm_inventario_peligros",
    "mm_vuln_valor",
    "mm_vuln_nivel",
    "mm_riesgo_valor",
    "mm_riesgo_nivel",
    "desnutricion_cronica",
    "pobreza_nbi",
    "latitud",
    "longitud",
    "altitud_m",
    "region_costa",
    "region_sierra",
    "region_selva_alta",
    "region_selva_baja",
)
FORECAST_FEATURES: tuple[str, ...] = (
    *CALENDAR_FEATURES,
    *CLIMATE_FEATURES,
    *OBSERVED_FEATURES,
    *STATIC_FEATURES,
)
FORECAST_DESCRIPTIONS: dict[str, str] = {
    "ult_lluvia_mm": "Lluvia del último mes conocido (t - h), mm",
    "ult_lluvia_3m_mm": "Lluvia acumulada de los 3 últimos meses conocidos, mm",
    "ult_lluvia_anom_mm": "Lluvia del último mes conocido menos su normal, mm",
    "ult_lluvia_ratio_clim": "Lluvia del último mes conocido / (normal + 1)",
    "ult_icen": "Último ICEN publicado (mes t - h - 2)",
    "ult_icen_previo": "ICEN publicado un mes antes (mes t - h - 3)",
    "ult_nino_costero": "1 si el último ICEN publicado es >= 0.4",
    "ult_emergencia": "1 si hubo emergencia en el último mes conocido",
    "emerg_prev_12m_conocido": "Meses con emergencia en los 12 meses hasta t - h",
    "emerg_mismo_mes_hist": "Años anteriores con emergencia en el mismo mes del año",
    "emerg_hist_tasa_conocida": "Proporción de meses con emergencia desde 2003 hasta t - h",
    "lluvia_clim_mm": "Lluvia normal (1991-2020) del mes pronosticado, mm",
}

RISK_LOW = "bajo"
RISK_MEDIUM = "medio"
RISK_HIGH = "alto"


class InvalidPeriodError(RiskModelError, ValueError):
    def __init__(self, period: str) -> None:
        super().__init__(f"mes inválido: {period!r} (se espera AAAA-MM)")


class HorizonOutOfRangeError(RiskModelError, ValueError):
    """The requested month is not between 1 and MAX_HORIZON months after the last data."""

    def __init__(self, target: str, last_known: str, horizon: int) -> None:
        if horizon < 1:
            why = f"{target} no es futuro: ya hay datos hasta {last_known}"
        else:
            why = (
                f"{target} está a {horizon} meses del último dato ({last_known}); el pronóstico "
                f"llega hasta {MAX_HORIZON} meses. Actualiza los datos (pnpm raw:ingest y "
                "pnpm dataset:build) para pronosticar meses más lejanos"
            )
        super().__init__(why)
        self.target = target
        self.last_known = last_known
        self.horizon = horizon


class UnknownDistrictError(RiskModelError, LookupError):
    def __init__(self, ubigeos: list[str]) -> None:
        super().__init__(f"distritos sin datos: {', '.join(ubigeos)}")
        self.ubigeos = ubigeos


def parse_period(period: str) -> tuple[int, int]:
    try:
        year_text, month_text = period.strip().split("-")
        year, month = int(year_text), int(month_text)
    except ValueError as exc:
        raise InvalidPeriodError(period) from exc
    if not 1 <= month <= 12 or len(year_text) != 4:
        raise InvalidPeriodError(period)
    return year, month


def format_period(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"


def add_months(period: str, months: int) -> str:
    year, month = parse_period(period)
    index = year * 12 + (month - 1) + months
    return format_period(index // 12, index % 12 + 1)


def months_between(start: str, end: str) -> int:
    """``end - start`` in months (positive when ``end`` is later)."""
    y0, m0 = parse_period(start)
    y1, m1 = parse_period(end)
    return (y1 - y0) * 12 + (m1 - m0)


def horizon_for(last_known: str, target: str) -> int:
    """Months from the last observed month to ``target``; raises when out of range."""
    horizon = months_between(last_known, target)
    if not 1 <= horizon <= MAX_HORIZON:
        raise HorizonOutOfRangeError(target, last_known, horizon)
    return horizon


def risk_level(probability: float, alert_threshold: float, base_rate: float) -> str:
    """``alto`` at or above the alert threshold; ``medio`` above the usual rate; else ``bajo``."""
    if math.isnan(probability):
        raise ValueError("probabilidad NaN")
    if probability >= alert_threshold:
        return RISK_HIGH
    if probability >= base_rate:
        return RISK_MEDIUM
    return RISK_LOW


@dataclass(frozen=True, slots=True)
class DistrictForecast:
    ubigeo: str
    departamento: str
    provincia: str
    distrito: str
    target_period: str
    data_until: str
    horizon: int
    probability: float
    level: str
    alert: bool
    alert_threshold: float
    base_rate: float
