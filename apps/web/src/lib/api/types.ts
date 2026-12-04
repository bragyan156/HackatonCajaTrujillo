/** Perfiles de uso. Documento maestro, seccion 12. */
export type PerfilId = 'asesor' | 'jefe'

export interface Perfil {
  id: PerfilId
  nombre: string
  cargo: string
  ambito: string
  tipo: 'interno' | 'externo'
}

/** Semaforo de riesgo. Documento maestro, seccion 6.1. */
export type NivelRiesgo = 'bajo' | 'expuesto' | 'vulnerable' | 'critico'

export type SeveridadEscenario = 'normal' | 'moderado' | 'fuerte'

export interface Escenario {
  id: string
  nombre: string
  severidad: SeveridadEscenario
  fechaCorte: string
  horizonteDias: 30 | 60 | 90
  cobertura: string[]
  estado: 'activo' | 'archivado'
}

export type EstadoGestion =
  | 'pendiente'
  | 'asignado'
  | 'contactado'
  | 'esperando-evidencia'
  | 'en-evaluacion'
  | 'intervencion-registrada'
  | 'seguimiento'
  | 'cerrado'

export type Segmento =
  | 'consumo'
  | 'microempresa'
  | 'pequena-empresa'
  | 'mediana-empresa'
  | 'hipotecario'

export type Actividad =
  | 'comercio'
  | 'agricultura'
  | 'ganaderia'
  | 'transporte'
  | 'restaurante'
  | 'manufactura'
  | 'servicios'

export interface ClienteCartera {
  clienteId: string
  negocio: string
  actividad: Actividad
  segmento: Segmento
  distrito: string
  provincia: string
  agencia: string
  asesor: string
  saldoCapital: number
  cuota: number
  diasAlVencimiento: number
  diasAtraso: number
  nivelRiesgo: NivelRiesgo
  probAtraso30: number
  perdidaProxy: number
  caidaIngresosEstimada: number
  exposicionDirecta: boolean
  exposicionLogistica: boolean
  estadoGestion: EstadoGestion
  /** From the API (synthetic portfolio + arrears model); absent in the sample data. */
  rubro?: string
  categoria?: string
  categoriaEsperada?: string
  estadoClimatico?: string
}

export interface FactorPredictivo {
  factor: string
  contribucion: number
  detalle: string
}

export interface AvisoClimatico {
  id: string
  fuente: 'SENAMHI' | 'ENFEN' | 'INDECI' | 'CENEPRED'
  titulo: string
  severidad: 'baja' | 'moderada' | 'alta' | 'extrema'
  vigenciaInicio: string
  vigenciaFin: string
  zonas: string[]
  url: string
}

export interface IndicadorCartera {
  etiqueta: string
  valor: number
  unidad: 'PEN' | 'creditos' | 'clientes' | 'porcentaje'
  variacion?: number
  nota?: string
}

/** Origen de los datos mostrados. Documento maestro, seccion 13.2. */
export interface Procedencia {
  origen: 'sintetico' | 'fuente-publica' | 'calculado'
  fechaCorte: string
  version: string
}
