from typing import Literal

from pydantic import BaseModel

from core.modules.credit_risk import (
    ARREARS_BUCKETS,
    CreditForecast,
    CreditPage,
    ForecastOptions,
    WindowTotals,
    ZoneDetail,
    ZoneForecast,
    ZoneMonth,
)

StateName = Literal["critico", "alto", "medio", "bajo", "sin_dato"]
CreditOrder = Literal["gasto", "prob_deterioro", "saldo", "dias_atraso", "prob_clima"]


class AdvisorOut(BaseModel):
    asesor_id: str
    agencia_id: str


class ForecastOptionsOut(BaseModel):
    data_until: str
    generated_at: str
    max_months: int
    estados: list[str]
    departamentos: list[str]
    agencias: list[str]
    asesores: list[AdvisorOut]
    rubros: list[str]
    tipos_credito: list[str]

    @classmethod
    def from_domain(cls, o: ForecastOptions) -> "ForecastOptionsOut":
        return cls(
            data_until=o.data_until,
            generated_at=o.generated_at,
            max_months=o.max_months,
            estados=list(o.estados),
            departamentos=list(o.departamentos),
            agencias=list(o.agencias),
            asesores=[AdvisorOut(asesor_id=a, agencia_id=g) for a, g in o.asesores],
            rubros=list(o.rubros),
            tipos_credito=list(o.tipos_credito),
        )


class WindowTotalsOut(BaseModel):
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

    @classmethod
    def from_domain(cls, t: WindowTotals) -> "WindowTotalsOut":
        return cls(
            meses=t.meses,
            periodo_desde=t.periodo_desde,
            periodo_hasta=t.periodo_hasta,
            zonas_por_estado=dict(t.zonas_por_estado),
            clientes=t.clientes,
            clientes_afectados=t.clientes_afectados,
            creditos=t.creditos,
            saldo_capital=t.saldo_capital,
            provision_constituida=t.provision_constituida,
            provision_requerida_esperada=t.provision_requerida_esperada,
            gasto_provisiones_esperado=t.gasto_provisiones_esperado,
            gasto_por_estado=dict(t.gasto_por_estado),
        )


class ForecastSummaryOut(BaseModel):
    data_until: str
    generated_at: str
    max_months: int
    totals: WindowTotalsOut


class ZoneOut(BaseModel):
    """A district over the window: climate state, clients and expected provision expense."""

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

    @classmethod
    def from_domain(cls, z: ZoneForecast) -> "ZoneOut":
        return cls(
            meses=z.meses,
            data_until=z.data_until,
            periodo_desde=z.periodo_desde,
            periodo_hasta=z.periodo_hasta,
            ubigeo=z.ubigeo,
            departamento=z.departamento,
            provincia=z.provincia,
            distrito=z.distrito,
            latitud=z.latitud,
            longitud=z.longitud,
            prob_max=z.prob_max,
            prob_alguna=z.prob_alguna,
            mes_pico=z.mes_pico,
            estado=z.estado,
            meses_alerta=z.meses_alerta,
            clientes=z.clientes,
            creditos=z.creditos,
            clientes_afectados=z.clientes_afectados,
            saldo_capital=z.saldo_capital,
            provision_constituida=z.provision_constituida,
            provision_requerida_esperada=z.provision_requerida_esperada,
            gasto_provisiones_esperado=z.gasto_provisiones_esperado,
        )


class ZoneMonthOut(BaseModel):
    periodo: str
    horizonte: int
    probabilidad: float
    estado: str

    @classmethod
    def from_domain(cls, m: ZoneMonth) -> "ZoneMonthOut":
        return cls(
            periodo=m.periodo, horizonte=m.horizonte, probabilidad=m.probabilidad, estado=m.estado
        )


class ZoneDetailOut(BaseModel):
    zone: ZoneOut
    months: list[ZoneMonthOut]

    @classmethod
    def from_domain(cls, d: ZoneDetail) -> "ZoneDetailOut":
        return cls(
            zone=ZoneOut.from_domain(d.zone),
            months=[ZoneMonthOut.from_domain(m) for m in d.months],
        )


class CreditOut(BaseModel):
    """A credit over the window: today and what is expected at its end."""

    meses: int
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
    prob_tramos: dict[str, float]

    @classmethod
    def from_domain(cls, c: CreditForecast) -> "CreditOut":
        return cls(
            meses=c.meses,
            periodo_hasta=c.periodo_hasta,
            credito_id=c.credito_id,
            cliente_id=c.cliente_id,
            nombre_cliente=c.nombre_cliente,
            asesor_id=c.asesor_id,
            agencia_id=c.agencia_id,
            ubigeo=c.ubigeo,
            departamento=c.departamento,
            provincia=c.provincia,
            distrito=c.distrito,
            tipo_credito=c.tipo_credito,
            rubro_actividad=c.rubro_actividad,
            estado_climatico=c.estado_climatico,
            prob_clima_max=c.prob_clima_max,
            saldo_capital=c.saldo_capital,
            sk_sin_garantia=c.sk_sin_garantia,
            sk_gar_preferida=c.sk_gar_preferida,
            sk_gar_muy_rapida=c.sk_gar_muy_rapida,
            sk_gar_autoliquidable=c.sk_gar_autoliquidable,
            dias_atraso_actual=c.dias_atraso_actual,
            categoria_actual=c.categoria_actual,
            tramo_probable=c.tramo_probable,
            dias_atraso_esperados=c.dias_atraso_esperados,
            categoria_esperada=c.categoria_esperada,
            prob_deterioro=c.prob_deterioro,
            afectado=c.afectado,
            provision_constituida=c.provision_constituida,
            provision_requerida_esperada=c.provision_requerida_esperada,
            gasto_provisiones_esperado=c.gasto_provisiones_esperado,
            prob_tramos={b.label: float(c.prob_tramos[b.index]) for b in ARREARS_BUCKETS},
        )


class CreditPageOut(BaseModel):
    items: list[CreditOut]
    total: int
    limit: int
    offset: int
    clientes: int
    gasto_provisiones_esperado: float

    @classmethod
    def from_domain(cls, p: CreditPage) -> "CreditPageOut":
        return cls(
            items=[CreditOut.from_domain(c) for c in p.items],
            total=p.total,
            limit=p.limit,
            offset=p.offset,
            clientes=p.clientes,
            gasto_provisiones_esperado=p.gasto_provisiones_esperado,
        )
