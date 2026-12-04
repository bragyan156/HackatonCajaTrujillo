from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from core.modules.credit_risk.domain.climate import HorizonRule


@dataclass(frozen=True, slots=True)
class PortfolioSettings:
    """How big and how long the synthetic portfolio is. ``last_period`` defaults to the last
    month of the climate data, so the portfolio and the climate end together."""

    clients: int = 3000
    first_period: str = "2021-01"
    last_period: str | None = None
    burn_in_months: int = 84
    seed: int = 42


@dataclass(frozen=True, slots=True)
class PortfolioSummary:
    output_dir: str
    clients: int
    credits: int
    snapshot_rows: int
    first_period: str
    last_period: str
    files: tuple[str, ...]
    # Share of active credits by category in the last month, and arrears > 30 days.
    last_month_categories: dict[str, float]
    arrears_over_30: float


@dataclass(frozen=True, slots=True)
class ArrearsSplit:
    """Rows of the arrears model for one period range.

    ``provision_by_bucket[i, b]`` is the provision row ``i`` would require in bucket ``b``
    (same balance and guarantees as at issue time); ``realized_provision`` is the provision
    actually required at ``t + h``; ``constituted`` the one held at ``t``.
    """

    x: NDArray[np.float64]
    y: NDArray[np.int64]
    horizon: NDArray[np.int64]
    current_bucket: NDArray[np.int64]
    issue_period: tuple[str, ...]
    ubigeo: tuple[str, ...]
    credit_type: tuple[str, ...]
    rubro: tuple[str, ...]
    provision_by_bucket: NDArray[np.float64]
    realized_provision: NDArray[np.float64]
    constituted: NDArray[np.float64]

    @property
    def rows(self) -> int:
        return int(self.y.size)


@dataclass(frozen=True, slots=True)
class ArrearsTrainingData:
    portfolio_dir: str
    features: tuple[str, ...]
    categorical: tuple[str, ...]
    category_levels: dict[str, tuple[str, ...]]
    train: ArrearsSplit
    test: ArrearsSplit
    train_until: str  # last target month of train
    test_from: str  # first issue month of test
    data_until: str


@dataclass(frozen=True, slots=True)
class ArrearsMetrics:
    rows: int
    log_loss: float
    bucket_accuracy: float
    category_accuracy: float
    # Credits that are Normal at t and end above Normal at t + h.
    deterioration_rate: float
    deterioration_recall: float  # among them, share the model gave P(worse) >= 0.5
    deterioration_auc: float
    expected_provision: float
    realized_provision: float

    @property
    def provision_error_pct(self) -> float:
        if self.realized_provision == 0:
            return 0.0
        return self.expected_provision / self.realized_provision - 1.0


@dataclass(frozen=True, slots=True)
class GroupImportance:
    group: str
    features: tuple[str, ...]
    log_loss_increase: float


@dataclass(frozen=True, slots=True)
class CandidateResult:
    """One model family of the comparison, fitted on the older train months only.

    ``valid`` picks the winner (the last train year, never seen while fitting); ``test`` is
    shown for reference."""

    name: str
    label: str
    valid: ArrearsMetrics
    test: ArrearsMetrics
    fit_seconds: float
    params: dict[str, float | int | str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ArrearsTrainingSummary:
    trained_at: str
    portfolio_dir: str
    data_until: str
    train_until: str
    test_from: str
    train_rows: int
    test_rows: int
    model_name: str
    features: tuple[str, ...]
    model: ArrearsMetrics
    baseline: ArrearsMetrics  # transition matrix: P(bucket at t + h | bucket at t, h)
    by_horizon: dict[int, ArrearsMetrics]
    importances: tuple[GroupImportance, ...]
    rubro_effect: dict[str, float] = field(default_factory=dict)
    model_path: str = ""
    # Model comparison: candidates fitted on targets before ``valid_from``, scored on the
    # credits issued from ``valid_from`` (still before ``test_from``); the lowest log loss
    # there wins and is refitted on the whole train period.
    valid_from: str = ""
    valid_rows: int = 0
    candidates: tuple[CandidateResult, ...] = ()
    baseline_valid: ArrearsMetrics | None = None
    feature_importances: dict[str, float] = field(default_factory=dict)
    by_horizon_baseline: dict[int, ArrearsMetrics] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class District:
    ubigeo: str
    departamento: str
    provincia: str
    distrito: str
    latitud: float
    longitud: float


@dataclass(frozen=True, slots=True)
class DistrictOutlook:
    """Forecast probability of a district for the months 1..N after the last data."""

    district: District
    probabilities: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class CreditPosition:
    """A credit as it stands at the last month of the portfolio."""

    credito_id: str
    cliente_id: str
    nombre_cliente: str
    asesor_id: str
    agencia_id: str
    ubigeo: str
    tipo_credito: str
    rubro_actividad: str
    saldo_capital: float
    sk_sin_garantia: float
    sk_gar_preferida: float
    sk_gar_muy_rapida: float
    sk_gar_autoliquidable: float
    elegible_planilla: bool
    pignoraticio: bool
    dias_atraso: int
    provision_constituida: float


@dataclass(frozen=True, slots=True)
class CurrentPortfolio:
    """Everything the forecast needs, aligned by position.

    ``features[h]`` holds one row per credit of ``credits`` for horizon ``h``.
    """

    data_until: str
    credits: tuple[CreditPosition, ...]
    features: dict[int, NDArray[np.float64]]
    outlook: tuple[DistrictOutlook, ...]
    rules: tuple[HorizonRule, ...]


@dataclass(frozen=True, slots=True)
class ZoneMonth:
    ubigeo: str
    periodo: str
    horizonte: int
    probabilidad: float
    estado: str


@dataclass(frozen=True, slots=True)
class ZoneForecast:
    """A district over the window of the next ``meses`` months."""

    meses: int
    data_until: str
    periodo_desde: str
    periodo_hasta: str
    ubigeo: str
    departamento: str
    provincia: str
    distrito: str
    latitud: float
    longitud: float
    prob_max: float
    prob_alguna: float
    mes_pico: str
    estado: str
    meses_alerta: int
    clientes: int
    creditos: int
    clientes_afectados: int
    saldo_capital: float
    provision_constituida: float
    provision_requerida_esperada: float
    gasto_provisiones_esperado: float


@dataclass(frozen=True, slots=True)
class CreditForecast:
    meses: int
    data_until: str
    periodo_hasta: str
    credito_id: str
    cliente_id: str
    nombre_cliente: str
    asesor_id: str
    agencia_id: str
    ubigeo: str
    departamento: str
    provincia: str
    distrito: str
    tipo_credito: str
    rubro_actividad: str
    estado_climatico: str
    prob_clima_max: float
    saldo_capital: float
    sk_sin_garantia: float
    sk_gar_preferida: float
    sk_gar_muy_rapida: float
    sk_gar_autoliquidable: float
    dias_atraso_actual: int
    categoria_actual: str
    tramo_probable: str
    dias_atraso_esperados: float
    categoria_esperada: str
    prob_deterioro: float
    afectado: bool
    provision_constituida: float
    provision_requerida_esperada: float
    gasto_provisiones_esperado: float
    prob_tramos: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class WindowTotals:
    meses: int
    periodo_desde: str
    periodo_hasta: str
    zonas_por_estado: dict[str, int]
    clientes: int
    clientes_afectados: int
    creditos: int
    saldo_capital: float
    provision_constituida: float
    provision_requerida_esperada: float
    gasto_provisiones_esperado: float
    gasto_por_estado: dict[str, float]


@dataclass(frozen=True, slots=True)
class ProvisionForecastRun:
    data_until: str
    generated_at: str
    max_months: int
    zone_months: tuple[ZoneMonth, ...]
    zones: tuple[ZoneForecast, ...]
    credits: tuple[CreditForecast, ...]
    totals: tuple[WindowTotals, ...]
    output_dir: str = ""
    files: tuple[str, ...] = ()

    def totals_for(self, months: int) -> WindowTotals:
        for total in self.totals:
            if total.meses == months:
                return total
        raise KeyError(months)
