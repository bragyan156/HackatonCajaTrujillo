import type { JobFilters } from '../types'

export const jobKeys = {
  all: ['jobs'] as const,
  list: (filters: JobFilters = {}) => [...jobKeys.all, 'list', filters] as const,
  detail: (id: string) => [...jobKeys.all, 'detail', id] as const,
}
