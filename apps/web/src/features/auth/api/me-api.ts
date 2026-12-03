import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { components } from '@repo/api-client'

export type Me = components['schemas']['MeOut']

export async function getMe(): Promise<Me> {
  return unwrap(await api.GET('/api/v1/me'))
}
