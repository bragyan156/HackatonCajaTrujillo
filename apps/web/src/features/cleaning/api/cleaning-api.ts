import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { JobAccepted } from '@/features/job/types'
import type { CleaningPipeline, CleaningPipelineCreate, CleaningRunCreate } from '../types'

export async function listPipelines(): Promise<CleaningPipeline[]> {
  return unwrap(await api.GET('/api/v1/cleaning/pipelines'))
}

export async function createPipeline(body: CleaningPipelineCreate): Promise<CleaningPipeline> {
  return unwrap(await api.POST('/api/v1/cleaning/pipelines', { body }))
}

export async function startCleaningRun(body: CleaningRunCreate): Promise<JobAccepted> {
  return unwrap(await api.POST('/api/v1/cleaning/runs', { body }))
}
