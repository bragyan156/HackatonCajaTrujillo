import type { NivelRiesgo, SeveridadEscenario } from '@/lib/api/types'
import { EVOLUCION_CARTERA, SALDO_CON_ATRASO } from './indicadores'
import { DISTRIBUCION } from './cartera'
import { ZONA } from './zona'

export interface CorteCartera {
  id: string
  etiqueta: string
  fechaCorte: string
  saldoConAtraso: number
  saldoVulnerable: number
  creditosPorNivel: Record<NivelRiesgo, number>
}

/** Fotografías mensuales ficticias. Los saldos son stocks al corte,
 * no sumas de varios meses ni historia real de Caja Trujillo.
 */
let CORTES: CorteCartera[] = [
  {
    id: '2026-07', etiqueta: 'Julio 2026', fechaCorte: '2026-07-01',
    saldoConAtraso: 3_612_000, saldoVulnerable: 14_600_000,
    creditosPorNivel: { critico: 140, vulnerable: 540, expuesto: 1600, bajo: 7720 },
  },
  {
    id: '2026-08', etiqueta: 'Agosto 2026', fechaCorte: '2026-08-01',
    saldoConAtraso: 3_974_800, saldoVulnerable: 15_400_000,
    creditosPorNivel: { critico: 170, vulnerable: 560, expuesto: 1740, bajo: 7530 },
  },
  {
    id: '2026-09', etiqueta: 'Septiembre 2026', fechaCorte: '2026-09-01',
    saldoConAtraso: 4_164_000, saldoVulnerable: 16_200_000,
    creditosPorNivel: { critico: 196, vulnerable: 620, expuesto: 1800, bajo: 7384 },
  },
  {
    id: '2026-10', etiqueta: 'Octubre 2026', fechaCorte: '2026-10-01',
    saldoConAtraso: 4_549_400, saldoVulnerable: 18_300_000,
    creditosPorNivel: { critico: 220, vulnerable: 668, expuesto: 1850, bajo: 7262 },
  },
  {
    id: '2026-11', etiqueta: 'Noviembre 2026', fechaCorte: '2026-11-01',
    saldoConAtraso: 4_885_200, saldoVulnerable: 21_700_000,
    creditosPorNivel: { critico: 260, vulnerable: 720, expuesto: 1900, bajo: 7120 },
  },
  {
    id: '2026-12', etiqueta: 'Diciembre 2026', fechaCorte: '2026-12-01',
    saldoConAtraso: SALDO_CON_ATRASO, saldoVulnerable: ZONA.saldoExpuesto,
    creditosPorNivel: {
      critico: DISTRIBUCION.find((d) => d.nivel === 'critico')!.clientes,
      vulnerable: DISTRIBUCION.find((d) => d.nivel === 'vulnerable')!.clientes,
      expuesto: DISTRIBUCION.find((d) => d.nivel === 'expuesto')!.clientes,
      bajo: DISTRIBUCION.find((d) => d.nivel === 'bajo')!.clientes,
    },
  },
]

export let OPCIONES_CORTE = [...CORTES].reverse().map((c) => ({ valor: c.id, etiqueta: c.etiqueta }))
export let CORTE_INICIAL = CORTES.at(-1)!.id

export function obtenerCorteCartera(corteId: string, severidad: SeveridadEscenario = 'fuerte') {
  const indice = CORTES.findIndex((c) => c.id === corteId)
  if (indice === -1) throw new Error(`Corte de cartera no disponible: ${corteId}`)
  const corte = CORTES[indice]!
  const creditos = Object.values(corte.creditosPorNivel).reduce((s, cantidad) => s + cantidad, 0)
  // Mantener la regla de escenarios que ya usa obtenerIndicadores.
  const factor = severidad === 'fuerte' ? 1 : severidad === 'moderado' ? 0.65 : 0.3
  let asignados = 0
  const distribucion = DISTRIBUCION.map((d) => {
    const clientes = d.nivel === 'bajo' ? creditos - asignados : Math.round(corte.creditosPorNivel[d.nivel] * factor)
    asignados += clientes
    return { nivel: d.nivel, clientes }
  })
  return {
    ...corte,
    carteraTotal: EVOLUCION_CARTERA[indice]!.y,
    saldoExpuesto: Math.round(corte.saldoVulnerable * factor),
    creditos,
    evolucion: EVOLUCION_CARTERA.slice(0, indice + 1),
    distribucion,
  }
}

/** Replaced by the API data after sign-in (see features/portfolio/cargar.ts). */
export function establecerCortes(cortes: CorteCartera[]) {
  CORTES = cortes
  OPCIONES_CORTE = [...CORTES].reverse().map((c) => ({ valor: c.id, etiqueta: c.etiqueta }))
  CORTE_INICIAL = CORTES.at(-1)!.id
}
