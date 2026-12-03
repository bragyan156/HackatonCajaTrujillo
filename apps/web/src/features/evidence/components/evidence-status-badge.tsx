import { Badge } from '@repo/ui'
import { type EvidenceStatus, STATUS_LABELS } from '../types'

const VARIANT: Record<
  EvidenceStatus,
  'default' | 'secondary' | 'destructive' | 'success' | 'outline'
> = {
  stored: 'secondary',
  queued: 'outline',
  extracting: 'outline',
  needs_review: 'default',
  failed: 'destructive',
  confirmed: 'success',
}

export function EvidenceStatusBadge({ status }: { status: EvidenceStatus }) {
  return <Badge variant={VARIANT[status]}>{STATUS_LABELS[status]}</Badge>
}
