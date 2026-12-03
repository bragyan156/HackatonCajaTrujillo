import { AGENCIAS, ZONA } from './zona'
import { DISTRIBUCION } from './cartera'
import type { SeveridadEscenario } from '@/lib/api/types'

/** Foto de cartera a fecha de corte. Supuestos de demostración, no resultados reales.
 * Saldo con atraso: saldo de créditos con al menos un día de atraso.
 * No equivale al importe de las cuotas vencidas ni a mora regulatoria.
 */
export const EVOLUCION_CARTERA = [
  { x: 'Jul', y: 103_200_000 },
  { x: 'Ago', y: 104_600_000 },
  { x: 'Sep', y: 104_100_000 },
  { x: 'Oct', y: 105_800_000 },
  { x: 'Nov', y: 106_200_000 },
  { x: 'Dic', y: 107_000_000 },
]

export const SALDO_CON_ATRASO = 5_350_000

/** Desgloses ficticios, consistentes con los totales de la zona.
 * La historia mensual se reparte por saldo de agencia. Es un supuesto de demo,
 * no una serie observada; la última agencia absorbe los redondeos.
 */
const DESGLOSE: Record<string, { saldoConAtraso: number; expuestos: number }> = {
  'AG-004': { saldoConAtraso: 1_150_000, expuestos: 336 },
  'AG-007': { saldoConAtraso: 900_000, expuestos: 258 },
  'AG-001': { saldoConAtraso: 1_800_000, expuestos: 630 },
  'AG-012': { saldoConAtraso: 1_000_000, expuestos: 462 },
  'AG-003': { saldoConAtraso: 500_000, expuestos: 260 },
}

function obtenerBase(agenciaId: string) {
  const agencia = AGENCIAS.find((a) => a.agenciaId === agenciaId)
  if (!agencia) {
    return {
      nombre: 'Todas las agencias',
      carteraTotal: ZONA.carteraTotal,
      saldoConAtraso: SALDO_CON_ATRASO,
      saldoExpuesto: ZONA.saldoExpuesto,
      creditos: ZONA.creditos,
      evolucion: EVOLUCION_CARTERA,
      distribucion: DISTRIBUCION,
    }
  }

  const desglose = DESGLOSE[agencia.agenciaId]!
  const evolucion = EVOLUCION_CARTERA.map((punto) => {
    const primeras = AGENCIAS.slice(0, -1).map((a) => Math.round(punto.y * a.carteraTotal / ZONA.carteraTotal))
    const saldo = agencia === AGENCIAS.at(-1)
      ? punto.y - primeras.reduce((s, valor) => s + valor, 0)
      : primeras[AGENCIAS.indexOf(agencia)]
    return { x: punto.x, y: saldo }
  })

  return {
    nombre: agencia.nombre,
    carteraTotal: agencia.carteraTotal,
    saldoConAtraso: desglose.saldoConAtraso,
    saldoExpuesto: agencia.saldoExpuesto,
    creditos: agencia.creditos,
    evolucion,
    distribucion: [
      { nivel: 'critico' as const, clientes: agencia.clientesCriticos },
      { nivel: 'vulnerable' as const, clientes: agencia.clientesPrioritarios - agencia.clientesCriticos },
      { nivel: 'expuesto' as const, clientes: desglose.expuestos },
      { nivel: 'bajo' as const, clientes: agencia.creditos - agencia.clientesPrioritarios - desglose.expuestos },
    ],
  }
}

export function obtenerIndicadores(agenciaId: string, severidad: SeveridadEscenario = 'fuerte') {
  const base = obtenerBase(agenciaId)
  if (severidad === 'fuerte') return base
  const factor = severidad === 'moderado' ? 0.65 : 0.3
  let asignados = 0
  const distribucion = base.distribucion.map((d) => {
    const clientes = d.nivel === 'bajo' ? base.creditos - asignados : Math.round(d.clientes * factor)
    asignados += clientes
    return { ...d, clientes }
  })
  return { ...base, saldoExpuesto: Math.round(base.saldoExpuesto * factor), distribucion }
}
