import type { AgenciaResumen } from '@/lib/mock/zona'
import type { Confianza, Peligro, Prediccion } from '@/lib/mock/prediccion'
import type { ForecastBatch, HazardName, RiskForecast } from './api/risk-api'

export const PELIGRO_A_API: Record<Peligro, HazardName> = {
  lluvias: 'rainfall',
  inundacion: 'flood',
  viento: 'wind',
}

const CONFIANZA: Record<RiskForecast['confidence'], Confianza> = {
  high: 'alta',
  medium: 'media',
  low: 'baja',
}

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'set', 'oct', 'nov', 'dic']

/** `2026-12-21`, `2026-12-29` -> `21 al 29 dic`. */
export function formatearVentana(inicio: string, fin: string): string {
  const [, mesInicio, diaInicio] = inicio.split('-').map(Number)
  const [, mesFin, diaFin] = fin.split('-').map(Number)
  const finTexto = `${diaFin} ${MESES[(mesFin ?? 1) - 1]}`
  if (mesInicio === mesFin) return `${diaInicio} al ${finTexto}`
  return `${diaInicio} ${MESES[(mesInicio ?? 1) - 1]} al ${finTexto}`
}

/** The label of the forecast source shown in the page eyebrow. */
export function etiquetaFuente(lote: Pick<ForecastBatch, 'source' | 'model_version'>): string {
  return lote.source === 'simulated' ? 'modelo simulado' : `modelo ${lote.model_version}`
}

/** Exposure of the agency's portfolio (demo figures) weighted by the model's probability. */
export function aPrediccion(agencia: AgenciaResumen, pronostico: RiskForecast): Prediccion {
  const probabilidad = pronostico.probability
  return {
    probabilidad,
    clientes: Math.round(agencia.clientesPrioritarios * probabilidad * 0.6),
    saldo: Math.round(agencia.saldoExpuesto * probabilidad * 0.42),
    ventana: formatearVentana(pronostico.window_start, pronostico.window_end),
    confianza: CONFIANZA[pronostico.confidence],
    senales: pronostico.signals,
    serie: pronostico.series.map((punto, i) => ({ dia: i + 1, valor: punto.probability })),
  }
}
