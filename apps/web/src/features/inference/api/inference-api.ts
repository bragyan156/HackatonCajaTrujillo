import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { PredictRequest, PredictResult } from '../types'

export async function predict(body: PredictRequest): Promise<PredictResult> {
  return unwrap(await api.POST('/api/v1/inference/predict', { body }))
}
