from dataclasses import asdict
from typing import Literal

from pydantic import BaseModel

from core.modules.portfolio import (
    AdvisorSummary,
    AgencyOutlook,
    AgencySummary,
    Client,
    ClimateAlert,
    Monitor,
    Profile,
    TrendPoint,
    Workspace,
)

RiskLevelName = Literal["critico", "vulnerable", "expuesto", "bajo"]


class ProfileOut(BaseModel):
    perfil: Literal["jefe", "asesor"]
    nombre: str
    cargo: str
    ambito: str
    asesor_id: str | None
    agencia_id: str | None

    @classmethod
    def from_domain(cls, p: Profile) -> "ProfileOut":
        return cls(**{**asdict(p), "perfil": p.perfil.value})


class AgencyOut(BaseModel):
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
    clientes_por_nivel: dict[RiskLevelName, int]
    clientes_afectados: int
    provision_constituida: float
    gasto_provisiones_esperado: float

    @classmethod
    def from_domain(cls, a: AgencySummary) -> "AgencyOut":
        return cls(**asdict(a))


class AdvisorOut(BaseModel):
    asesor_id: str
    nombre: str
    agencia_id: str
    agencia: str
    clientes: int
    saldo_capital: float
    clientes_por_nivel: dict[RiskLevelName, int]
    clientes_afectados: int
    gasto_provisiones_esperado: float

    @classmethod
    def from_domain(cls, a: AdvisorSummary) -> "AdvisorOut":
        return cls(**asdict(a))


class WorkspaceOut(BaseModel):
    data_until: str
    generated_at: str
    zone_name: str
    profile: ProfileOut
    agencies: list[AgencyOut]
    advisors: list[AdvisorOut]

    @classmethod
    def from_domain(cls, w: Workspace) -> "WorkspaceOut":
        return cls(
            data_until=w.data_until,
            generated_at=w.generated_at,
            zone_name=w.zone_name,
            profile=ProfileOut.from_domain(w.profile),
            agencies=[AgencyOut.from_domain(a) for a in w.agencies],
            advisors=[AdvisorOut.from_domain(a) for a in w.advisors],
        )


class PortfolioClientOut(BaseModel):
    """A client and the arrears model's forecast for the next 3 months."""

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
    nivel_riesgo: RiskLevelName
    estado_climatico: str
    prob_clima: float
    afectado: bool
    provision_constituida: float
    provision_requerida_esperada: float
    gasto_provisiones_esperado: float

    @classmethod
    def from_domain(cls, c: Client) -> "PortfolioClientOut":
        return cls(**asdict(c), nivel_riesgo=c.nivel_riesgo.value)


class TrendPointOut(BaseModel):
    periodo: str
    creditos: int
    saldo_capital: float
    saldo_con_atraso: float
    provision_constituida: float

    @classmethod
    def from_domain(cls, p: TrendPoint) -> "TrendPointOut":
        return cls(**asdict(p))


class MonthPointOut(BaseModel):
    periodo: str
    probabilidad: float


class AgencyOutlookOut(BaseModel):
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
    confianza: Literal["alta", "media", "baja"]
    serie: list[MonthPointOut]

    @classmethod
    def from_domain(cls, a: AgencyOutlook) -> "AgencyOutlookOut":
        return cls(**asdict(a))


class ClimateAlertOut(BaseModel):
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

    @classmethod
    def from_domain(cls, a: ClimateAlert) -> "ClimateAlertOut":
        return cls(**asdict(a))


class MonitorOut(BaseModel):
    meses: int
    data_until: str
    periodo_desde: str
    periodo_hasta: str
    agencies: list[AgencyOutlookOut]
    alerts: list[ClimateAlertOut]

    @classmethod
    def from_domain(cls, m: Monitor) -> "MonitorOut":
        return cls(
            meses=m.meses,
            data_until=m.data_until,
            periodo_desde=m.periodo_desde,
            periodo_hasta=m.periodo_hasta,
            agencies=[AgencyOutlookOut.from_domain(a) for a in m.agencies],
            alerts=[ClimateAlertOut.from_domain(a) for a in m.alerts],
        )
