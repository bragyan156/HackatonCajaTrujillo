"""Pydantic request and response schemas for CAUCE endpoints."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel

from core.modules.cauce import (
    AgenciaItem,
    AlertaItem,
    AsesorItem,
    ClienteCarteraItem,
    ClienteDetalle,
    DistritoRiesgo,
    IntervencionItem,
    ResumenCartera,
    SimulacionClienteImpacto,
    SimulacionResultado,
)


class FactorRiesgoOut(BaseModel):
    factor: str
    peso: float
    valor: Any = None


class ClienteCarteraOut(BaseModel):
    credito_id: str
    cliente_id: str
    codigo_cliente: str
    nombre: str
    tipo_credito_sbs: str
    producto: str
    sector_economico: str
    rubro_actividad: str
    dependencia_climatica_max: int
    ubigeo: str
    distrito: str
    provincia: str
    latitud: float | None = None
    longitud: float | None = None
    agencia_id: str | None = None
    agencia_nombre: str | None = None
    asesor_id: str | None = None
    asesor_nombre: str | None = None
    saldo_capital: float
    cuota_mensual: float
    dias_atraso: int
    calificacion_sbs: str
    provision_actual: float
    tipo_garantia_sbs: str
    valor_garantia: float
    es_reprogramado: bool
    es_refinanciado: bool
    prob_deterioro_60d: float
    prob_deterioro_30d: float
    nivel_riesgo: str
    perdida_esperada: float
    prob_emergencia_climatica: float
    factores: list[FactorRiesgoOut]
    estado_gestion: str

    @classmethod
    def from_domain(cls, d: ClienteCarteraItem) -> "ClienteCarteraOut":
        return cls(
            credito_id=d.credito_id,
            cliente_id=d.cliente_id,
            codigo_cliente=d.codigo_cliente,
            nombre=d.nombre,
            tipo_credito_sbs=d.tipo_credito_sbs,
            producto=d.producto,
            sector_economico=d.sector_economico,
            rubro_actividad=d.rubro_actividad,
            dependencia_climatica_max=d.dependencia_climatica_max,
            ubigeo=d.ubigeo,
            distrito=d.distrito,
            provincia=d.provincia,
            latitud=d.latitud,
            longitud=d.longitud,
            agencia_id=d.agencia_id,
            agencia_nombre=d.agencia_nombre,
            asesor_id=d.asesor_id,
            asesor_nombre=d.asesor_nombre,
            saldo_capital=d.saldo_capital,
            cuota_mensual=d.cuota_mensual,
            dias_atraso=d.dias_atraso,
            calificacion_sbs=d.calificacion_sbs,
            provision_actual=d.provision_actual,
            tipo_garantia_sbs=d.tipo_garantia_sbs,
            valor_garantia=d.valor_garantia,
            es_reprogramado=d.es_reprogramado,
            es_refinanciado=d.es_refinanciado,
            prob_deterioro_60d=d.prob_deterioro_60d,
            prob_deterioro_30d=d.prob_deterioro_30d,
            nivel_riesgo=d.nivel_riesgo,
            perdida_esperada=d.perdida_esperada,
            prob_emergencia_climatica=d.prob_emergencia_climatica,
            factores=[
                FactorRiesgoOut(factor=f.factor, peso=f.peso, valor=f.valor) for f in d.factores
            ],
            estado_gestion=d.estado_gestion,
        )


class ClienteDetalleOut(BaseModel):
    cartera: ClienteCarteraOut
    tipo_persona: str
    fuente_ingreso_persona: str
    canal_contacto: str | None = None
    antiguedad_negocio_meses: int
    antiguedad_cliente_meses: int
    num_entidades_sf: int
    deuda_total_sf: float
    deuda_vencida_sf: float
    nuevos_creditos_3m: int
    peor_calificacion_sf: str | None = None
    ventas_mensuales_est: float | None = None
    excedente_neto_mensual: float | None = None

    @classmethod
    def from_domain(cls, d: ClienteDetalle) -> "ClienteDetalleOut":
        return cls(
            cartera=ClienteCarteraOut.from_domain(d.cartera),
            tipo_persona=d.tipo_persona,
            fuente_ingreso_persona=d.fuente_ingreso_persona,
            canal_contacto=d.canal_contacto,
            antiguedad_negocio_meses=d.antiguedad_negocio_meses,
            antiguedad_cliente_meses=d.antiguedad_cliente_meses,
            num_entidades_sf=d.num_entidades_sf,
            deuda_total_sf=d.deuda_total_sf,
            deuda_vencida_sf=d.deuda_vencida_sf,
            nuevos_creditos_3m=d.nuevos_creditos_3m,
            peor_calificacion_sf=d.peor_calificacion_sf,
            ventas_mensuales_est=d.ventas_mensuales_est,
            excedente_neto_mensual=d.excedente_neto_mensual,
        )


class DistritoRiesgoOut(BaseModel):
    ubigeo: str
    nombre: str
    provincia: str
    departamento: str
    latitud: float | None = None
    longitud: float | None = None
    inund_riesgo_nivel: int | None = None
    mm_riesgo_nivel: int | None = None
    vias_km: float | None = None
    prob_emergencia_climatica: float
    lluvia_anom_lag1_mm: float | None = None
    lluvia_3m_mm: float | None = None
    icen_lag1: float | None = None
    nino_costero: bool
    clientes_expuestos: int
    saldo_expuesto: float

    @classmethod
    def from_domain(cls, d: DistritoRiesgo) -> "DistritoRiesgoOut":
        return cls(**d.__dict__)


class AlertaOut(BaseModel):
    alerta_id: str
    tipo: str
    nivel_riesgo: str | None = None
    titulo: str
    detalle: str | None = None
    asesor_id: str | None = None
    cliente_id: str | None = None
    credito_id: str | None = None
    ubigeo: str | None = None
    leida_at: datetime | None = None
    created_at: datetime

    @classmethod
    def from_domain(cls, d: AlertaItem) -> "AlertaOut":
        return cls(**d.__dict__)


class IntervencionOut(BaseModel):
    intervencion_id: str
    cliente_id: str
    credito_id: str | None = None
    asesor_id: str | None = None
    cliente_nombre: str | None = None
    codigo_cliente: str | None = None
    asesor_nombre: str | None = None
    fecha_alerta: datetime
    nivel_riesgo_asignado: str
    nivel_verificacion: int
    tipo_accion: str
    tiene_evidencia_digital: bool
    evidencias_count: int
    estado_negocio: str | None = None
    compromiso_pago_fecha: date | None = None
    resultado: str
    observaciones: str | None = None

    @classmethod
    def from_domain(cls, d: IntervencionItem) -> "IntervencionOut":
        return cls(**d.__dict__)


class IntervencionCreateIn(BaseModel):
    cliente_id: str
    credito_id: str | None = None
    asesor_id: str | None = None
    nivel_riesgo_asignado: str = "naranja"
    nivel_verificacion: int = 1
    tipo_accion: str = "contacto_preventivo"
    estado_negocio: str | None = None
    compromiso_pago_fecha: date | None = None
    observaciones: str | None = None


class IntervencionUpdateIn(BaseModel):
    resultado: str | None = None
    estado_negocio: str | None = None
    observaciones: str | None = None
    compromiso_pago_fecha: date | None = None


class AgenciaOut(BaseModel):
    agencia_id: str
    agencia_nombre: str
    ubigeo_agencia: str
    total_clientes: int
    clientes_criticos: int
    saldo_total: float
    saldo_en_riesgo: float

    @classmethod
    def from_domain(cls, d: AgenciaItem) -> "AgenciaOut":
        return cls(**d.__dict__)


class AsesorOut(BaseModel):
    asesor_id: str
    agencia_id: str
    nombre: str
    activo: bool
    total_clientes: int
    clientes_criticos: int
    intervenciones_pendientes: int

    @classmethod
    def from_domain(cls, d: AsesorItem) -> "AsesorOut":
        return cls(**d.__dict__)


class ResumenCarteraOut(BaseModel):
    total_clientes: int
    total_creditos: int
    saldo_total: float
    saldo_expuesto_critico: float
    provision_actual_total: float
    perdida_esperada_total: float
    conteo_por_nivel: dict[str, int]
    alertas_pendientes: int
    intervenciones_pendientes: int

    @classmethod
    def from_domain(cls, d: ResumenCartera) -> "ResumenCarteraOut":
        return cls(**d.__dict__)


class SimulacionIn(BaseModel):
    horizonte_meses: int = 6
    severidad: str = "fuerte"


class SimulacionClienteImpactoOut(BaseModel):
    cliente_id: str
    codigo_cliente: str
    nombre: str
    tipo_credito_sbs: str
    distrito: str
    saldo_capital: float
    dias_atraso_actual: int
    dias_atraso_proyectado: int
    calificacion_actual: str
    calificacion_proyectada: str
    provision_actual: float
    provision_requerida: float
    gasto_provisiones: float
    nueva_mora_30d: float

    @classmethod
    def from_domain(cls, d: SimulacionClienteImpacto) -> "SimulacionClienteImpactoOut":
        return cls(**d.__dict__)


class SimulacionOut(BaseModel):
    horizonte_meses: int
    severidad: str
    total_clientes_evaluados: int
    clientes_criticos: int
    provision_actual_total: float
    provision_requerida_total: float
    gasto_provisiones_total: float
    nueva_mora_30d_total: float
    top_pareto: list[SimulacionClienteImpactoOut]

    @classmethod
    def from_domain(cls, d: SimulacionResultado) -> "SimulacionOut":
        return cls(
            horizonte_meses=d.horizonte_meses,
            severidad=d.severidad,
            total_clientes_evaluados=d.total_clientes_evaluados,
            clientes_criticos=d.clientes_criticos,
            provision_actual_total=d.provision_actual_total,
            provision_requerida_total=d.provision_requerida_total,
            gasto_provisiones_total=d.gasto_provisiones_total,
            nueva_mora_30d_total=d.nueva_mora_30d_total,
            top_pareto=[SimulacionClienteImpactoOut.from_domain(i) for i in d.top_pareto],
        )
