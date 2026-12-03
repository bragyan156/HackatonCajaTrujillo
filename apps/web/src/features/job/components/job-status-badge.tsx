import { Badge } from '@repo/ui'
import type { JobStatus } from '../types'

const VARIANTS = {
  queued: 'secondary',
  running: 'default',
  succeeded: 'success',
  failed: 'destructive',
} as const

export function JobStatusBadge({ status }: { status: JobStatus }) {
  return <Badge variant={VARIANTS[status]}>{status}</Badge>
}
