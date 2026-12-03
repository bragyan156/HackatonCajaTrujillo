import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { JobAccepted } from '@/features/job/types'
import type { ExtractionCreate, ExtractionRun } from '../types'

export async function listExtractions(): Promise<ExtractionRun[]> {
  return unwrap(await api.GET('/api/v1/extractions'))
}

export async function startExtraction(body: ExtractionCreate): Promise<JobAccepted> {
  return unwrap(await api.POST('/api/v1/extractions', { body }))
}
