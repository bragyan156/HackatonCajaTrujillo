import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { ProvisionSummary, ProvisionZone } from '../types'

export async function getProvisionSummary(meses: number): Promise<ProvisionSummary> {
  return unwrap(await api.GET('/api/v1/credit-risk/forecast/summary', { params: { query: { meses } } }))
}

/** Districts where the institution has clients, for the next `meses` months. */
export async function listProvisionZones(meses: number): Promise<ProvisionZone[]> {
  return unwrap(
    await api.GET('/api/v1/credit-risk/forecast/zones', {
      params: { query: { meses, solo_con_clientes: true } },
    }),
  )
}
