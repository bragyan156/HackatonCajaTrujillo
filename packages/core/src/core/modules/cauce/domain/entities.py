"""Pure-Python domain entities for the CAUCE climate-credit risk module."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any


@dataclass(frozen=True)
class FactorRiesgo:
    factor: str
    peso: float
    valor: Any


@dataclass(frozen=True)
class ClienteCarteraItem:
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
    latitud: float | None
    longitud: float | None
    agencia_id: str | None
    agencia_nombre: str | None
    asesor_id: str | None
    asesor_nombre: str | None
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
    factores: list[FactorRiesgo] = field(default_factory=list)
    estado_gestion: str = "pendiente"


@dataclass(frozen=True)
class ClienteDetalle:
    cartera: ClienteCarteraItem
    tipo_persona: str
    fuente_ingreso_persona: str
    canal_contacto: str | None
    antiguedad_negocio_meses: int
    antiguedad_cliente_meses: int
    num_entidades_sf: int
    deuda_total_sf: float
    deuda_vencida_sf: float
    nuevos_creditos_3m: int
    peor_calificacion_sf: str | None
    ventas_mensuales_est: float | None
    excedente_neto_mensual: float | None


@dataclass(frozen=True)
class DistritoRiesgo:
    ubigeo: str
    nombre: str
    provincia: str
    departamento: str
    latitud: float | None
    longitud: float | None
    inund_riesgo_nivel: int | None
    mm_riesgo_nivel: int | None
    vias_km: float | None
    prob_emergencia_climatica: float
    lluvia_anom_lag1_mm: float | None
    lluvia_3m_mm: float | None
    icen_lag1: float | None
    nino_costero: bool
    clientes_expuestos: int
    saldo_expuesto: float


@dataclass(frozen=True)
class AlertaItem:
    alerta_id: str
    tipo: str
    nivel_riesgo: str | None
    titulo: str
    detalle: str | None
    asesor_id: str | None
    cliente_id: str | None
    credito_id: str | None
    ubigeo: str | None
    leida_at: datetime | None
    created_at: datetime


@dataclass(frozen=True)
class IntervencionItem:
    intervencion_id: str
    cliente_id: str
    credito_id: str | None
    asesor_id: str | None
    cliente_nombre: str | None
    codigo_cliente: str | None
    asesor_nombre: str | None
    fecha_alerta: datetime
    nivel_riesgo_asignado: str
    nivel_verificacion: int
    tipo_accion: str
    tiene_evidencia_digital: bool
    evidencias_count: int
    estado_negocio: str | None
    compromiso_pago_fecha: date | None
    resultado: str
    observaciones: str | None


@dataclass(frozen=True)
class CreateIntervencionInput:
    cliente_id: str
    credito_id: str | None
    asesor_id: str | None
    nivel_riesgo_asignado: str
    nivel_verificacion: int
    tipo_accion: str
    estado_negocio: str | None = None
    compromiso_pago_fecha: date | None = None
    observaciones: str | None = None


@dataclass(frozen=True)
class UpdateIntervencionInput:
    resultado: str | None = None
    estado_negocio: str | None = None
    observaciones: str | None = None
    compromiso_pago_fecha: date | None = None


@dataclass(frozen=True)
class AgenciaItem:
    agencia_id: str
    agencia_nombre: str
    ubigeo_agencia: str
    total_clientes: int
    clientes_criticos: int
    saldo_total: float
    saldo_en_riesgo: float


@dataclass(frozen=True)
class AsesorItem:
    asesor_id: str
    agencia_id: str
    nombre: str
    activo: bool
    total_clientes: int
    clientes_criticos: int
    intervenciones_pendientes: int


@dataclass(frozen=True)
class ResumenCartera:
    total_clientes: int
    total_creditos: int
    saldo_total: float
    saldo_expuesto_critico: float
    provision_actual_total: float
    perdida_esperada_total: float
    conteo_por_nivel: dict[str, int]
    alertas_pendientes: int
    intervenciones_pendientes: int


@dataclass(frozen=True)
class SimulacionClienteImpacto:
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


@dataclass(frozen=True)
class SimulacionResultado:
    horizonte_meses: int
    severidad: str
    total_clientes_evaluados: int
    clientes_criticos: int
    provision_actual_total: float
    provision_requerida_total: float
    gasto_provisiones_total: float
    nueva_mora_30d_total: float
    top_pareto: list[SimulacionClienteImpacto]
