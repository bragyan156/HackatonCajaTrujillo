import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { Source, SourceCreate } from '../types'

export async function listSources(): Promise<Source[]> {
  return unwrap(await api.GET('/api/v1/sources'))
}

export async function createSource(body: SourceCreate): Promise<Source> {
  return unwrap(await api.POST('/api/v1/sources', { body }))
}
