import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { ApiError } from '@repo/api-client'
import type { Horizonte } from '@/lib/mock/prediccion'
import { getRiskForecast, type HazardName } from '../api/risk-api'

export const riskKeys = {
  all: ['risk'] as const,
  forecast: (hazard: HazardName, horizonDays: Horizonte, ubigeos: string[]) =>
    [...riskKeys.all, 'forecast', hazard, horizonDays, [...ubigeos].sort()] as const,
}

/** The model has no forecast for this hazard yet (the API answers `hazard_not_supported`). */
export function isHazardNotSupported(error: unknown): boolean {
  return error instanceof ApiError && error.code === 'hazard_not_supported'
}

export function useRiskForecast(hazard: HazardName, horizonDays: Horizonte, ubigeos: string[]) {
  return useQuery({
    queryKey: riskKeys.forecast(hazard, horizonDays, ubigeos),
    queryFn: () => getRiskForecast(hazard, horizonDays, ubigeos),
    // The screen offers "Reintentar"; automatic retries would only delay the error.
    retry: false,
    staleTime: 60_000,
    placeholderData: keepPreviousData,
  })
}
