import { Insignia, type TonoInsignia } from '@/features/laboratorio/Insignia'
import { ESTADOS_TAREA } from '@/features/laboratorio/etiquetas'
import type { JobStatus } from '../types'

const TONOS: Record<JobStatus, TonoInsignia> = {
  queued: 'neutro',
  running: 'activo',
  succeeded: 'exito',
  failed: 'error',
}

export function JobStatusBadge({ status }: { status: JobStatus }) {
  return <Insignia tono={TONOS[status]}>{ESTADOS_TAREA[status]}</Insignia>
}
