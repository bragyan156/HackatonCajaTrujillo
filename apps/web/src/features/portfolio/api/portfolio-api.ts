import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { PortfolioData, PortfolioMonitor } from '../types'

export async function getPortfolioMonitor(meses: number): Promise<PortfolioMonitor> {
  return unwrap(await api.GET('/api/v1/portfolio/monitor', { params: { query: { meses } } }))
}

/** Everything the screens need at sign-in, scoped by the API to the caller's role. */
export async function getPortfolioData(): Promise<PortfolioData> {
  const [workspace, clients, trend, monitor] = await Promise.all([
    api.GET('/api/v1/portfolio/workspace').then(unwrap),
    api.GET('/api/v1/portfolio/clients').then(unwrap),
    api.GET('/api/v1/portfolio/trend').then(unwrap),
    getPortfolioMonitor(3),
  ])
  return { workspace, clients, trend, monitor }
}
