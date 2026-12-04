import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { getPortfolioData, getPortfolioMonitor } from '../api/portfolio-api'

export const portfolioKeys = {
  all: ['portfolio'] as const,
  data: () => [...portfolioKeys.all, 'data'] as const,
  monitor: (meses: number) => [...portfolioKeys.all, 'monitor', meses] as const,
}

export function usePortfolioData(enabled: boolean) {
  return useQuery({
    queryKey: portfolioKeys.data(),
    queryFn: getPortfolioData,
    enabled,
    retry: false,
    staleTime: Infinity,
  })
}

export function usePortfolioMonitor(meses: number) {
  return useQuery({
    queryKey: portfolioKeys.monitor(meses),
    queryFn: () => getPortfolioMonitor(meses),
    retry: false,
    staleTime: 5 * 60_000,
    placeholderData: keepPreviousData,
  })
}
