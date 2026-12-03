import { type EvidenceStatus, STATUS_LABELS } from '../types'

const COLOR: Record<EvidenceStatus, string> = {
  stored: 'text-tinta-2 border-divisor-alto',
  queued: 'text-gris border-divisor-alto',
  extracting: 'text-gris border-divisor-alto',
  needs_review: 'text-expuesto border-expuesto',
  failed: 'text-critico border-critico',
  confirmed: 'text-bajo border-bajo',
}

export function EstadoEvidencia({ status }: { status: EvidenceStatus }) {
  return (
    <span className={`inline-flex items-center rounded-control border px-2.5 py-1 text-meta ${COLOR[status]}`}>
      {STATUS_LABELS[status]}
    </span>
  )
}
