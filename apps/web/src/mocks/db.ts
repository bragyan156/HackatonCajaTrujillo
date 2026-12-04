import type { components } from '@repo/api-client'

type S = components['schemas']

export interface MockDb {
  evidence: S['EvidenceOut'][]
}

export const IDS = {
  user: '00000000-0000-4000-8000-000000000001',
}

function seed(): MockDb {
  return { evidence: [] }
}

export let mockDb: MockDb = seed()

export function resetMockDb(): void {
  mockDb = seed()
}
