import { unwrap } from '@repo/api-client'
import type { components } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { Horizonte } from '@/lib/mock/prediccion'

type S = components['schemas']

export type ForecastBatch = S['ForecastBatchOut']
export type RiskForecast = S['RiskForecastOut']
export type HazardName = ForecastBatch['hazard']

export async function getRiskForecast(
  hazard: HazardName,
  horizonDays: Horizonte,
  ubigeos: string[],
): Promise<ForecastBatch> {
  return unwrap(
    await api.GET('/api/v1/risk/forecast', {
      params: { query: { hazard, horizon_days: horizonDays, ubigeo: ubigeos } },
    }),
  )
}
