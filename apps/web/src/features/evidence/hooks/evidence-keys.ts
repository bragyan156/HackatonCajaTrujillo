import type { EvidenceFilters } from '../types'

export const evidenceKeys = {
  all: ['evidence'] as const,
  list: (filters: EvidenceFilters) => [...evidenceKeys.all, 'list', filters] as const,
  detail: (id: string) => [...evidenceKeys.all, 'detail', id] as const,
  image: (id: string) => [...evidenceKeys.all, 'image', id] as const,
  summary: (clientCode: string) => [...evidenceKeys.all, 'summary', clientCode] as const,
}
