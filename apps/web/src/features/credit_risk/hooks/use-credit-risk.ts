import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { getProvisionSummary, listProvisionZones } from '../api/credit-risk-api'

export const creditRiskKeys = {
  all: ['credit-risk'] as const,
  summary: (meses: number) => [...creditRiskKeys.all, 'summary', meses] as const,
  zones: (meses: number) => [...creditRiskKeys.all, 'zones', meses] as const,
}

// The forecast is recomputed by the worker, not per request: a few minutes of cache is safe.
const STALE = 5 * 60_000

export function useProvisionSummary(meses: number) {
  return useQuery({
    queryKey: creditRiskKeys.summary(meses),
    queryFn: () => getProvisionSummary(meses),
    retry: false,
    staleTime: STALE,
    placeholderData: keepPreviousData,
  })
}

export function useProvisionZones(meses: number) {
  return useQuery({
    queryKey: creditRiskKeys.zones(meses),
    queryFn: () => listProvisionZones(meses),
    retry: false,
    staleTime: STALE,
    placeholderData: keepPreviousData,
  })
}
