import type { NivelRiesgo } from '../api/types'

/** Datos de presentación: las cifras opcionales proceden del pronóstico de la API. */
export interface EscenarioVigilancia {
  id: string
  titulo: string
  evento: string
  zona: string
  tipo: string
  nivel: NivelRiesgo
  fecha: string
  escenario: string
  detalle: string
  probabilidad?: number
  clientes?: number
  mesPico?: string
}

/** Escenarios ficticios de vigilancia. No son avisos oficiales descargados. */
export let VIGILANCIA: EscenarioVigilancia[] = [
  { id: 'VIG-01', evento: 'Lluvias intensas', titulo: 'Lluvias intensas en el valle de Moche', zona: 'Laredo · Moche · Trujillo', tipo: 'clima', nivel: 'critico', fecha: '2026-12-01', escenario: 'esc-2026-fuerte', detalle: 'Preparar contacto a negocios con exposición directa y baja capacidad de continuidad. Validar afectación con el cliente antes de registrar una intervención.' },
  { id: 'VIG-02', evento: 'Desborde', titulo: 'Desborde en el corredor de Virú', zona: 'Virú · La Libertad', tipo: 'clima', nivel: 'critico', fecha: '2026-12-01', escenario: 'esc-2026-fuerte', detalle: 'Escenario de desborde para revisar negocios agrícolas y comerciales próximos al corredor. La ubicación no prueba daño individual.' },
  { id: 'VIG-03', evento: 'Lluvias estacionales', titulo: 'Lluvias estacionales en Lambayeque', zona: 'Chiclayo Norte', tipo: 'clima', nivel: 'expuesto', fecha: '2026-11-30', escenario: 'esc-2026-moderado', detalle: 'Revisar continuidad operativa, existencias y dependencia de proveedores. Reevaluar cuando exista nueva información.' },
  { id: 'VIG-04', evento: 'Interrupción vial', titulo: 'Interrupción del corredor de Chepén', zona: 'Chepén · La Libertad', tipo: 'via', nivel: 'vulnerable', fecha: '2026-12-01', escenario: 'esc-2026-fuerte', detalle: 'Interrupción logística ficticia para la demostración. Priorizar transporte y negocios que dependan de entregas diarias.' },
  { id: 'VIG-05', evento: 'Acceso limitado', titulo: 'Acceso limitado al valle de Virú', zona: 'Virú · La Libertad', tipo: 'via', nivel: 'vulnerable', fecha: '2026-11-30', escenario: 'esc-2026-moderado', detalle: 'Evaluar contacto remoto antes de programar una visita. No asumir transitabilidad ni planificar rutas reales con esta información.' },
]

export const FUENTES = [
  { nombre: 'SENAMHI', uso: 'Meteorología e hidrología', url: 'https://www.senamhi.gob.pe/' },
  { nombre: 'ENFEN', uso: 'Escenarios de El Niño', url: 'https://www.gob.pe/enfen' },
  { nombre: 'SIGRID', uso: 'Capas de amenaza', url: 'https://sigrid.cenepred.gob.pe/sigridv3/' },
  { nombre: 'INDECI', uso: 'Emergencias reportadas', url: 'https://www.gob.pe/indeci' },
]

/** Replaced by the model's alerts after sign-in (see features/portfolio/cargar.ts). */
export function establecerVigilancia(alertas: typeof VIGILANCIA) {
  VIGILANCIA = alertas
}
