import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { Model, ModelVersion } from '../types'

export async function listModels(): Promise<Model[]> {
  return unwrap(await api.GET('/api/v1/models'))
}

export async function promoteVersion(modelId: string, version: number): Promise<ModelVersion> {
  return unwrap(
    await api.POST('/api/v1/models/{model_id}/versions/{version}/promote', {
      params: { path: { model_id: modelId, version } },
    }),
  )
}

export async function archiveVersion(modelId: string, version: number): Promise<ModelVersion> {
  return unwrap(
    await api.POST('/api/v1/models/{model_id}/versions/{version}/archive', {
      params: { path: { model_id: modelId, version } },
    }),
  )
}
