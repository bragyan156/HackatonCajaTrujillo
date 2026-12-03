import type { components } from '@repo/api-client'

export type Job = components['schemas']['JobOut']
export type JobAccepted = components['schemas']['JobAcceptedOut']
export type JobStatus = Job['status']
export type JobType = Job['type']

export const TERMINAL_STATUSES: readonly JobStatus[] = ['succeeded', 'failed']
export const JOB_TYPES: readonly JobType[] = [
  'extraction',
  'cleaning',
  'training',
  'batch_inference',
  'image_extraction',
]
export const JOB_STATUSES: readonly JobStatus[] = ['queued', 'running', 'succeeded', 'failed']

export function isTerminal(status: JobStatus | undefined): boolean {
  return status !== undefined && TERMINAL_STATUSES.includes(status)
}

export interface JobFilters {
  type?: JobType | undefined
  status?: JobStatus | undefined
}
