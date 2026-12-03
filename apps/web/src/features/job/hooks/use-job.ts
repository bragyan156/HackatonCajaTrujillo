import { useQuery } from '@tanstack/react-query'
import { getJob, listJobs } from '../api/job-api'
import { isTerminal, type JobFilters } from '../types'
import { jobKeys } from './job-keys'

export const JOB_POLL_INTERVAL_MS = 2000

/** Polls `/jobs/{id}` every 2s until the job is succeeded or failed. */
export function useJob(jobId: string | undefined, { intervalMs = JOB_POLL_INTERVAL_MS } = {}) {
  return useQuery({
    queryKey: jobKeys.detail(jobId ?? ''),
    queryFn: () => getJob(jobId as string),
    enabled: Boolean(jobId),
    refetchInterval: (query) => (isTerminal(query.state.data?.status) ? false : intervalMs),
  })
}

export function useJobs(filters: JobFilters = {}) {
  return useQuery({
    queryKey: jobKeys.list(filters),
    queryFn: () => listJobs(filters),
    refetchInterval: 5000,
  })
}
