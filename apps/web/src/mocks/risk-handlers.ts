import type { components } from '@repo/api-client'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'

type S = components['schemas']

const base = `${env.apiUrl}/api/v1/risk`

/** Probability the mocked model gives each district (ubigeo); any other district gets 0.2. */
export const MOCK_RISK_PROBABILITY: Record<string, number> = {
  '131201': 0.73, // Virú
  '130401': 0.64, // Chepén
  '130101': 0.41, // Trujillo
  '140101': 0.55, // Chiclayo
  '130105': 0.3, // La Esperanza
}

export function makeForecastBatch(
  ubigeos: string[],
  overrides: Partial<S['ForecastBatchOut']> = {},
): S['ForecastBatchOut'] {
  const horizonDays = overrides.horizon_days ?? 30
  return {
    hazard: 'rainfall',
    horizon_days: horizonDays,
    generated_at: '2026-12-03T06:00:00Z',
    model_version: 'lluvias-2026.12',
    source: 'model',
    forecasts: ubigeos.map((ubigeo) => ({
      ubigeo,
      probability: MOCK_RISK_PROBABILITY[ubigeo] ?? 0.2,
      window_start: '2026-12-21',
      window_end: '2026-12-29',
      confidence: 'medium',
      signals: ['Acumulado previsto sobre el percentil 90'],
      series: Array.from({ length: horizonDays }, (_, i) => ({
        date: new Date(Date.UTC(2026, 11, 4 + i)).toISOString().slice(0, 10),
        probability: i === 20 ? (MOCK_RISK_PROBABILITY[ubigeo] ?? 0.2) : 0.05,
      })),
    })),
    ...overrides,
  }
}

/** Like model 1: it only covers rainfall; any other hazard answers `hazard_not_supported`. */
export const riskHandlers = [
  http.get(`${base}/forecast`, ({ request }) => {
    const url = new URL(request.url)
    const hazard = (url.searchParams.get('hazard') ?? 'rainfall') as S['ForecastBatchOut']['hazard']
    if (hazard !== 'rainfall') {
      return HttpResponse.json(
        { error: { code: 'hazard_not_supported', message: 'The risk model does not cover this hazard yet' } },
        { status: 422 },
      )
    }
    const horizon = Number(url.searchParams.get('horizon_days') ?? 30)
    return HttpResponse.json({
      data: makeForecastBatch(url.searchParams.getAll('ubigeo'), { hazard, horizon_days: horizon }),
    })
  }),
  http.get(`${base}/hazards`, () => HttpResponse.json({ data: { hazards: ['rainfall'] } })),
]
