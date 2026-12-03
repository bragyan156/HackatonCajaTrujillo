import { unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type { Job, JobFilters } from '../types'

export async function listJobs(filters: JobFilters = {}): Promise<Job[]> {
  return unwrap(await api.GET('/api/v1/jobs', { params: { query: filters } }))
}

export async function getJob(jobId: string): Promise<Job> {
  return unwrap(await api.GET('/api/v1/jobs/{job_id}', { params: { path: { job_id: jobId } } }))
}
