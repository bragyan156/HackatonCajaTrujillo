import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { JobAccepted } from '@/features/job/types'
import type { TrainingJob, TrainingJobCreate } from '../types'

export async function listTrainingJobs(): Promise<TrainingJob[]> {
  return unwrap(await api.GET('/api/v1/training/jobs'))
}

export async function startTraining(body: TrainingJobCreate): Promise<JobAccepted> {
  return unwrap(await api.POST('/api/v1/training/jobs', { body }))
}
