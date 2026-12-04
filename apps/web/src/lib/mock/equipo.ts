import { CARTERA } from './cartera'
import type { ClienteCartera, NivelRiesgo } from '@/lib/api/types'
import diego from '@/assets/avatares/diego.svg?inline'
import marisol from '@/assets/avatares/marisol.svg?inline'
import carlos from '@/assets/avatares/carlos.svg?inline'
import elena from '@/assets/avatares/elena.svg?inline'

export interface AsesorResumen {
  id: string
  nombre: string
  avatar: string
  agencia: string
  disponibilidad: 'disponible' | 'en-campo' | 'sin-cupo'
  capacidadSemanal: number
  contactosProgramados: number
}

/** Estados manuales ficticios; no indican presencia ni conexión en tiempo real.
 * La lista de clientes es una muestra de 8 registros, no los 10 000 créditos.
 */
export let ASESORES: AsesorResumen[] = [
  { id: 'AS-01', nombre: 'Diego Ramos', avatar: diego, agencia: 'Trujillo Centro', disponibilidad: 'disponible', capacidadSemanal: 12, contactosProgramados: 8 },
  { id: 'AS-02', nombre: 'Marisol Peña', avatar: marisol, agencia: 'Virú', disponibilidad: 'en-campo', capacidadSemanal: 9, contactosProgramados: 7 },
  { id: 'AS-03', nombre: 'Carlos Medina', avatar: carlos, agencia: 'Chepén', disponibilidad: 'sin-cupo', capacidadSemanal: 9, contactosProgramados: 9 },
  { id: 'AS-04', nombre: 'Elena Rojas', avatar: elena, agencia: 'La Esperanza', disponibilidad: 'disponible', capacidadSemanal: 9, contactosProgramados: 5 },
]

export const ORDEN_RIESGO: NivelRiesgo[] = ['critico', 'vulnerable', 'expuesto', 'bajo']

export function clientesDe(asesor: AsesorResumen): ClienteCartera[] {
  return CARTERA.filter((c) => c.asesor === asesor.nombre).sort(
    (a, b) => ORDEN_RIESGO.indexOf(a.nivelRiesgo) - ORDEN_RIESGO.indexOf(b.nivelRiesgo)
      || a.diasAlVencimiento - b.diasAlVencimiento,
  )
}

export const DISPONIBILIDAD = {
  disponible: { texto: 'Disponible', color: 'text-bajo' },
  'en-campo': { texto: 'En campo', color: 'text-expuesto' },
  'sin-cupo': { texto: 'Sin cupo', color: 'text-tinta-2' },
} as const

/** Replaced by the API data after sign-in (see features/portfolio/cargar.ts). */
export function establecerAsesores(asesores: AsesorResumen[]) {
  ASESORES = asesores
}
