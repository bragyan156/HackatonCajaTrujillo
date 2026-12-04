import { apiFetch } from '@/lib/api/client'
import type { Actividad, ClienteCartera, EstadoGestion, NivelRiesgo, Segmento } from '@/lib/api/types'

export interface BackendFactor {
  factor: string
  peso: number
  valor?: unknown
}

export interface BackendCarteraItem {
  credito_id: string
  cliente_id: string
  codigo_cliente: string
  nombre: string
  tipo_credito_sbs: string
  producto: string
  sector_economico: string
  rubro_actividad: string
  dependencia_climatica_max: number
  ubigeo: string
  distrito: string
  provincia: string
  latitud: number | null
  longitud: number | null
  agencia_id: string | null
  agencia_nombre: string | null
  asesor_id: string | null
  asesor_nombre: string | null
  saldo_capital: number
  cuota_mensual: number
  dias_atraso: number
  calificacion_sbs: string
  provision_actual: number
  tipo_garantia_sbs: string
  valor_garantia: number
  es_reprogramado: boolean
  es_refinanciado: boolean
  prob_deterioro_60d: number
  prob_deterioro_30d: number
  nivel_riesgo: 'verde' | 'amarillo' | 'naranja' | 'rojo'
  perdida_esperada: number
  prob_emergencia_climatica: number
  factores: BackendFactor[]
  estado_gestion: string
}

export interface BackendIntervencion {
  intervencion_id: string
  cliente_id: string
  credito_id: string | null
  asesor_id: string | null
  cliente_nombre: string | null
  codigo_cliente: string | null
  asesor_nombre: string | null
  fecha_alerta: string
  nivel_riesgo_asignado: string
  nivel_verificacion: number
  tipo_accion: string
  tiene_evidencia_digital: boolean
  evidencias_count: number
  estado_negocio: string | null
  compromiso_pago_fecha: string | null
  resultado: string
  observaciones: string | null
}

export interface BackendSimulacionImpacto {
  cliente_id: string
  codigo_cliente: string
  nombre: string
  tipo_credito_sbs: string
  distrito: string
  saldo_capital: number
  dias_atraso_actual: number
  dias_atraso_proyectado: number
  calificacion_actual: string
  calificacion_proyectada: string
  provision_actual: number
  provision_requerida: number
  gasto_provisiones: number
  nueva_mora_30d: number
}

export interface BackendSimulacionOut {
  horizonte_meses: number
  severidad: string
  total_clientes_evaluados: number
  clientes_criticos: number
  provision_actual_total: number
  provision_requerida_total: number
  gasto_provisiones_total: number
  nueva_mora_30d_total: number
  top_pareto: BackendSimulacionImpacto[]
}

const NIVEL_MAP: Record<string, NivelRiesgo> = {
  verde: 'bajo',
  amarillo: 'expuesto',
  naranja: 'vulnerable',
  rojo: 'critico',
}

const SEGMENTO_MAP: Record<string, Segmento> = {
  microempresa: 'microempresa',
  pequena_empresa: 'pequena-empresa',
  mediana_empresa: 'mediana-empresa',
  consumo_no_revolvente: 'consumo',
  consumo_revolvente: 'consumo',
  hipotecario: 'hipotecario',
}

const ACTIVIDAD_MAP: Record<string, Actividad> = {
  comercio: 'comercio',
  agricultura: 'agricultura',
  transporte: 'transporte',
  servicios: 'servicios',
  manufactura: 'manufactura',
  construccion: 'servicios',
}

export function mapBackendCliente(b: BackendCarteraItem): ClienteCartera {
  return {
    clienteId: b.cliente_id,
    negocio: b.nombre,
    actividad: ACTIVIDAD_MAP[b.sector_economico] ?? 'comercio',
    segmento: SEGMENTO_MAP[b.tipo_credito_sbs] ?? 'microempresa',
    distrito: b.distrito,
    provincia: b.provincia,
    agencia: b.agencia_nombre ?? 'Sin agencia',
    asesor: b.asesor_nombre ?? 'Sin asignar',
    saldoCapital: b.saldo_capital,
    cuota: b.cuota_mensual,
    diasAlVencimiento: 15,
    diasAtraso: b.dias_atraso,
    nivelRiesgo: NIVEL_MAP[b.nivel_riesgo] ?? 'bajo',
    probAtraso30: b.prob_deterioro_30d || b.prob_deterioro_60d,
    perdidaProxy: b.perdida_esperada,
    caidaIngresosEstimada: Math.min(0.6, b.prob_emergencia_climatica * 0.45),
    exposicionDirecta: b.dependencia_climatica_max >= 4,
    exposicionLogistica: b.sector_economico === 'transporte' || b.rubro_actividad === 'restaurante',
    estadoGestion: (b.estado_gestion as EstadoGestion) || 'pendiente',
  }
}

export const cauceApi = {
  listCartera: () => apiFetch<BackendCarteraItem[]>('/api/v1/cauce/cartera'),
  listIntervenciones: (clienteId?: string) =>
    apiFetch<BackendIntervencion[]>(
      clienteId ? `/api/v1/cauce/intervenciones?cliente_id=${encodeURIComponent(clienteId)}` : '/api/v1/cauce/intervenciones',
    ),
  createIntervencion: (payload: {
    cliente_id: string
    credito_id?: string | null
    asesor_id?: string | null
    nivel_riesgo_asignado: string
    nivel_verificacion: number
    tipo_accion: string
    estado_negocio?: string | null
    compromiso_pago_fecha?: string | null
    observaciones?: string | null
  }) =>
    apiFetch<BackendIntervencion>('/api/v1/cauce/intervenciones', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  simularEscenario: (horizonte_meses: number, severidad: string) =>
    apiFetch<BackendSimulacionOut>('/api/v1/cauce/escenarios/simular', {
      method: 'POST',
      body: JSON.stringify({ horizonte_meses, severidad }),
    }),
}
