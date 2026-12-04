import type { AgenciaResumen } from './zona'

export type Peligro = 'lluvias' | 'inundacion' | 'viento'
export type Horizonte = 7 | 15 | 30

export const PELIGROS: { id: Peligro; etiqueta: string; detalle: string }[] = [
  { id: 'lluvias', etiqueta: 'Lluvias intensas', detalle: 'Acumulados de precipitación y suelos saturados' },
  { id: 'inundacion', etiqueta: 'Inundación y desborde', detalle: 'Ríos, drenaje y zonas bajas' },
  { id: 'viento', etiqueta: 'Viento costero', detalle: 'Ráfagas y afectación de operaciones' },
]

export const HORIZONTES: { dias: Horizonte; etiqueta: string }[] = [
  { dias: 7, etiqueta: '7 días' },
  { dias: 15, etiqueta: '15 días' },
  { dias: 30, etiqueta: '30 días' },
]

/** Probabilidad base a 30 días por agencia y peligro. Valores sintéticos. */
const BASE: Record<string, Record<Peligro, number>> = {
  'AG-004': { lluvias: 0.82, inundacion: 0.76, viento: 0.35 },
  'AG-007': { lluvias: 0.68, inundacion: 0.61, viento: 0.28 },
  'AG-001': { lluvias: 0.47, inundacion: 0.39, viento: 0.31 },
  'AG-012': { lluvias: 0.58, inundacion: 0.5, viento: 0.44 },
  'AG-003': { lluvias: 0.34, inundacion: 0.27, viento: 0.22 },
}

const FACTOR: Record<Horizonte, number> = { 7: 0.45, 15: 0.7, 30: 1 }
const INICIO: Record<Horizonte, number> = { 7: 3, 15: 8, 30: 17 }
const DURACION: Record<Horizonte, number> = { 7: 3, 15: 5, 30: 8 }
const CONFIANZA: Record<Horizonte, Confianza> = { 7: 'alta', 15: 'media', 30: 'baja' }

export type Confianza = 'alta' | 'media' | 'baja'

export interface Prediccion {
  probabilidad: number
  clientes: number
  saldo: number
  ventana: string
  confianza: Confianza
  senales: string[]
  serie: { dia: number; valor: number }[]
}

const SENALES: Record<Peligro, string[]> = {
  lluvias: [
    'Acumulado previsto sobre el percentil 90 histórico',
    'Suelo con humedad por encima de lo normal',
    'Antecedente de lluvias intensas en el mismo mes',
  ],
  inundacion: [
    'Caudal de ríos por encima del umbral de alerta',
    'Drenaje limitado en zonas bajas',
    'Antecedente de desborde en el corredor',
  ],
  viento: [
    'Ráfagas previstas sobre el umbral operativo',
    'Cartera con estructuras ligeras',
    'Antecedente de interrupciones por viento',
  ],
}

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'set', 'oct', 'nov', 'dic']
const CORTE = new Date(2026, 11, 3)

function fecha(dias: number) {
  const d = new Date(CORTE)
  d.setDate(d.getDate() + dias)
  return d
}

function ventana(horizonte: Horizonte, desfase: number) {
  const inicio = fecha(INICIO[horizonte] + desfase)
  const fin = fecha(INICIO[horizonte] + desfase + DURACION[horizonte])
  return `${inicio.getDate()} al ${fin.getDate()} ${MESES[fin.getMonth()]}`
}

export function predecir(agencia: AgenciaResumen, peligro: Peligro, horizonte: Horizonte): Prediccion {
  const desfase = Number(agencia.agenciaId.slice(-1)) % 3
  const probabilidad = Math.round((BASE[agencia.agenciaId]?.[peligro] ?? 0.3) * FACTOR[horizonte] * 100) / 100
  const clientes = Math.round(agencia.clientesPrioritarios * probabilidad * 0.6)
  const saldo = Math.round(agencia.saldoExpuesto * probabilidad * 0.42)
  const pico = INICIO[horizonte] + desfase + DURACION[horizonte] / 2
  const ancho = DURACION[horizonte] * 0.9
  const serie = Array.from({ length: horizonte }, (_, i) => {
    const dia = i + 1
    const valor = probabilidad * Math.exp(-((dia - pico) ** 2) / (2 * ancho ** 2))
    return { dia, valor: Math.round(valor * 100) / 100 }
  })
  return {
    probabilidad,
    clientes,
    saldo,
    ventana: ventana(horizonte, desfase),
    confianza: CONFIANZA[horizonte],
    senales: SENALES[peligro],
    serie,
  }
}
