import type { EstadoGestion } from './api/types'

export const ESTADOS: Record<EstadoGestion, string> = {
  pendiente: 'Pendiente',
  asignado: 'Asignado',
  contactado: 'Contactado',
  'esperando-evidencia': 'Esperando evidencia',
  'en-evaluacion': 'En evaluación',
  'intervencion-registrada': 'Propuesta registrada',
  seguimiento: 'Seguimiento',
  cerrado: 'Cerrado',
}

export interface EvidenciaLocal {
  id: string
  nombre: string
  tipo: string
  contenido: string
  fecha: string
  revision: 'pendiente' | 'validada' | 'rechazada'
}

export interface EventoGestion {
  id: string
  fecha: string
  responsable: string
  accion: string
  detalle: string
}

export interface CasoLocal {
  estado: EstadoGestion
  historial: EventoGestion[]
  evidencias: EvidenciaLocal[]
  alternativa?: string
  proximaRevision?: string
}

export type CasosLocales = Record<string, CasoLocal>

export const ALTERNATIVAS = [
  'Orientación preventiva',
  'Evaluar reprogramación',
  'Evaluar periodo de gracia',
  'Evaluar ampliación de plazo',
  'Evaluar refinanciación',
  'Sin cambio de condiciones',
]
