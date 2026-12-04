"""The synthetic portfolio as the web shows it: clients, advisors, agencies, the monthly
history and the climate outlook of the model, scoped to who is looking."""

from dataclasses import dataclass
from enum import StrEnum


class RiskLevel(StrEnum):
    """Traffic light of a client, from the arrears model's probability of deterioration."""

    CRITICO = "critico"
    VULNERABLE = "vulnerable"
    EXPUESTO = "expuesto"
    BAJO = "bajo"


RISK_ORDER: tuple[RiskLevel, ...] = (
    RiskLevel.CRITICO,
    RiskLevel.VULNERABLE,
    RiskLevel.EXPUESTO,
    RiskLevel.BAJO,
)

# P(the credit ends the window in a worse SBS category). In the synthetic run the median is
# ~0.03, the 90th percentile ~0.23 and the 99th ~0.77.
RISK_THRESHOLDS: tuple[tuple[float, RiskLevel], ...] = (
    (0.5, RiskLevel.CRITICO),
    (0.2, RiskLevel.VULNERABLE),
    (0.05, RiskLevel.EXPUESTO),
)

# Climate states (from the rainfall model) that count as exposure.
ALERT_STATES: frozenset[str] = frozenset({"critico", "alto"})

# The client list carries this forecast window (months).
CLIENT_WINDOW = 3


def risk_level(prob_deterioro: float) -> RiskLevel:
    for threshold, level in RISK_THRESHOLDS:
        if prob_deterioro >= threshold:
            return level
    return RiskLevel.BAJO


class Viewer(StrEnum):
    MANAGER = "jefe"
    ADVISOR = "asesor"


# --- what the reader loads -----------------------------------------------------------------


@dataclass(frozen=True)
class Client:
    """A client with active credits in the last month, aggregated over its credits, with the
    arrears model's forecast for the next ``CLIENT_WINDOW`` months."""

    cliente_id: str
    nombre: str
    rubro: str
    tipo_persona: str
    tipo_local: str
    agencia_id: str
    asesor_id: str
    ubigeo: str
    departamento: str
    provincia: str
    distrito: str
    latitud: float
    longitud: float
    creditos: int
    tipo_credito: str
    saldo_capital: float
    cuota_mensual: float
    dias_atraso: int
    categoria: str
    categoria_esperada: str
    dias_atraso_esperados: float
    prob_deterioro: float
    estado_climatico: str
    prob_clima: float
    afectado: bool
    provision_constituida: float
    provision_requerida_esperada: float
    gasto_provisiones_esperado: float

    @property
    def nivel_riesgo(self) -> RiskLevel:
        return risk_level(self.prob_deterioro)


@dataclass(frozen=True)
class Advisor:
    asesor_id: str
    agencia_id: str
    nombre: str
    # The advisor's login (auth user id), when they have one.
    user_id: str | None = None


@dataclass(frozen=True)
class TrendRow:
    """Monthly stock of one advisor's portfolio (credits with balance that month)."""

    periodo: str
    agencia_id: str
    asesor_id: str
    creditos: int
    saldo_capital: float
    saldo_con_atraso: float
    provision_constituida: float


@dataclass(frozen=True)
class DistrictOutlook:
    """The rainfall model over a window of ``meses`` months for one district."""

    meses: int
    ubigeo: str
    departamento: str
    provincia: str
    distrito: str
    latitud: float
    longitud: float
    prob_max: float
    mes_pico: str
    estado: str


@dataclass(frozen=True)
class DistrictMonth:
    ubigeo: str
    periodo: str
    horizonte: int
    probabilidad: float
    estado: str


@dataclass(frozen=True)
class PortfolioData:
    data_until: str
    generated_at: str
    max_months: int
    clients: tuple[Client, ...]
    advisors: tuple[Advisor, ...]
    trend: tuple[TrendRow, ...]
    outlooks: tuple[DistrictOutlook, ...]
    months: tuple[DistrictMonth, ...]


@dataclass(frozen=True)
class PortfolioConfig:
    """Who the demo accounts are: managers (admin) see the zone, advisors see one advisor."""

    zone_name: str
    zone_departments: tuple[str, ...]
    manager_name: str
    demo_advisor_id: str


# --- what the service returns --------------------------------------------------------------


@dataclass(frozen=True)
class Profile:
    perfil: Viewer
    nombre: str
    cargo: str
    ambito: str
    asesor_id: str | None
    agencia_id: str | None


@dataclass(frozen=True)
class AgencySummary:
    agencia_id: str
    nombre: str
    departamento: str
    provincia: str
    ubigeo: str
    latitud: float
    longitud: float
    asesores: int
    clientes: int
    creditos: int
    saldo_capital: float
    saldo_con_atraso: float
    clientes_por_nivel: dict[str, int]
    clientes_afectados: int
    provision_constituida: float
    gasto_provisiones_esperado: float


@dataclass(frozen=True)
class AdvisorSummary:
    asesor_id: str
    nombre: str
    agencia_id: str
    agencia: str
    clientes: int
    saldo_capital: float
    clientes_por_nivel: dict[str, int]
    clientes_afectados: int
    gasto_provisiones_esperado: float


@dataclass(frozen=True)
class Workspace:
    data_until: str
    generated_at: str
    zone_name: str
    profile: Profile
    agencies: tuple[AgencySummary, ...]
    advisors: tuple[AdvisorSummary, ...]


@dataclass(frozen=True)
class TrendPoint:
    periodo: str
    creditos: int
    saldo_capital: float
    saldo_con_atraso: float
    provision_constituida: float


@dataclass(frozen=True)
class MonthPoint:
    periodo: str
    probabilidad: float


@dataclass(frozen=True)
class AgencyOutlook:
    """An agency over the window: its most exposed district and the clients in districts on
    alert (climate state ``alto`` or ``critico``)."""

    agencia_id: str
    nombre: str
    ubigeo: str
    latitud: float
    longitud: float
    prob_max: float
    mes_pico: str
    estado: str
    distrito_pico: str
    clientes: int
    clientes_expuestos: int
    saldo_expuesto: float
    confianza: str
    serie: tuple[MonthPoint, ...]


@dataclass(frozen=True)
class ClimateAlert:
    ubigeo: str
    distrito: str
    provincia: str
    agencia_id: str
    agencia: str
    estado: str
    prob_max: float
    mes_pico: str
    clientes: int
    saldo_capital: float


@dataclass(frozen=True)
class Monitor:
    meses: int
    data_until: str
    periodo_desde: str
    periodo_hasta: str
    agencies: tuple[AgencyOutlook, ...]
    alerts: tuple[ClimateAlert, ...]
