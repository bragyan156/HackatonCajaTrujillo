import type { NivelRiesgo } from '@/lib/api/types'

export interface AgenciaResumen {
  agenciaId: string
  /** INEI district code, to ask the risk model about the agency's district. */
  ubigeo: string
  nombre: string
  provincia: string
  jefe: string
  asesores: number
  creditos: number
  saldoExpuesto: number
  carteraTotal: number
  clientesCriticos: number
  clientesPrioritarios: number
  capacidadSemanal: number
  contactadosSemana: number
  perdidaProxy: number
  nivelRiesgo: NivelRiesgo
  /** Map position, when the API knows it. */
  latitud?: number
  longitud?: number
}

/** Zona Norte. Cinco agencias sinteticas. */
export let AGENCIAS: AgenciaResumen[] = [
  {
    agenciaId: 'AG-004',
    ubigeo: '131201',
    nombre: 'Virú',
    provincia: 'La Libertad',
    jefe: 'Elena Gutiérrez',
    asesores: 6,
    creditos: 1420,
    saldoExpuesto: 7_280_000,
    carteraTotal: 14_900_000,
    clientesCriticos: 118,
    clientesPrioritarios: 342,
    capacidadSemanal: 54,
    contactadosSemana: 48,
    perdidaProxy: 1_104_000,
    nivelRiesgo: 'critico',
  },
  {
    agenciaId: 'AG-007',
    ubigeo: '130401',
    nombre: 'Chepén',
    provincia: 'La Libertad',
    jefe: 'Raúl Mendoza',
    asesores: 5,
    creditos: 1180,
    saldoExpuesto: 5_640_000,
    carteraTotal: 13_200_000,
    clientesCriticos: 86,
    clientesPrioritarios: 268,
    capacidadSemanal: 45,
    contactadosSemana: 31,
    perdidaProxy: 824_000,
    nivelRiesgo: 'critico',
  },
  {
    agenciaId: 'AG-001',
    ubigeo: '130101',
    nombre: 'Trujillo Centro',
    provincia: 'La Libertad',
    jefe: 'Carmen Soto',
    asesores: 11,
    creditos: 3240,
    saldoExpuesto: 6_120_000,
    carteraTotal: 41_600_000,
    clientesCriticos: 64,
    clientesPrioritarios: 286,
    capacidadSemanal: 99,
    contactadosSemana: 92,
    perdidaProxy: 538_000,
    nivelRiesgo: 'vulnerable',
  },
  {
    agenciaId: 'AG-012',
    ubigeo: '140101',
    nombre: 'Chiclayo Norte',
    provincia: 'Lambayeque',
    jefe: 'Walter Príncipe',
    asesores: 8,
    creditos: 2460,
    saldoExpuesto: 3_190_000,
    carteraTotal: 26_800_000,
    clientesCriticos: 31,
    clientesPrioritarios: 142,
    capacidadSemanal: 72,
    contactadosSemana: 70,
    perdidaProxy: 287_000,
    nivelRiesgo: 'vulnerable',
  },
  {
    agenciaId: 'AG-003',
    ubigeo: '130105',
    nombre: 'La Esperanza',
    provincia: 'La Libertad',
    jefe: 'Nilda Vargas',
    asesores: 7,
    creditos: 1700,
    saldoExpuesto: 920_000,
    carteraTotal: 10_500_000,
    clientesCriticos: 13,
    clientesPrioritarios: 42,
    capacidadSemanal: 63,
    contactadosSemana: 39,
    perdidaProxy: 137_000,
    nivelRiesgo: 'expuesto',
  },
]

export let ZONA = {
  nombre: 'Zona Norte',
  saldoExpuesto: 23_150_000,
  carteraTotal: 107_000_000,
  creditos: 10_000,
  clientesPrioritarios: 1080,
  clientesCriticos: 312,
  perdidaProxy: 2_890_000,
  perdidaConIntervencion: 2_312_000,
  capacidadSemanal: 333,
  contactadosSemana: 280,
}

/** Proyeccion de perdida acumulada. Documento maestro, seccion 10. */
export const PROYECCION = [
  { x: 'Mes 0', y: 0 },
  { x: 'Mes 3', y: 410_000 },
  { x: 'Mes 6', y: 980_000 },
  { x: 'Mes 12', y: 1_740_000 },
  { x: 'Mes 18', y: 2_210_000 },
  { x: 'Mes 24', y: 2_580_000 },
  { x: 'Mes 36', y: 2_890_000 },
]

export interface DecisionPendiente {
  id: string
  titulo: string
  detalle: string
  impacto: string
  urgencia: 'alta' | 'media'
}

export const DECISIONES: DecisionPendiente[] = [
  {
    id: 'DEC-01',
    titulo: 'Reforzar Virú con 2 asesores',
    detalle: 'Virú cubre 54 de 342 prioritarios. La Esperanza tiene 24 contactos libres.',
    impacto: 'Alcanzaría 96 contactos y cubriría 28 % de sus prioritarios',
    urgencia: 'alta',
  },
  {
    id: 'DEC-02',
    titulo: 'Escalar 14 casos de Chepén a Riesgos',
    detalle: 'Saldo por encima de S/ 50 000 y evidencia de afectación directa.',
    impacto: 'S/ 912 000 de saldo pasarían a evaluación especializada',
    urgencia: 'alta',
  },
  {
    id: 'DEC-03',
    titulo: 'Revisar el escenario de Chiclayo Norte',
    detalle: 'El aviso de SENAMHI bajó de severidad alta a moderada hace dos días.',
    impacto: '142 prioritarios podrían reclasificarse a expuesto',
    urgencia: 'media',
  },
]

/** Replaced by the API data after sign-in (see features/portfolio/cargar.ts). */
export function establecerZona(d: { agencias: AgenciaResumen[]; zona: typeof ZONA }) {
  AGENCIAS = d.agencias
  ZONA = d.zona
}
