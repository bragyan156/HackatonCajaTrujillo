import { ListChecksIcon } from '@phosphor-icons/react'
import { Link } from 'react-router'
import { Vacio } from '@/components/Estados'
import { BarraProgreso } from '@/features/laboratorio/BarraProgreso'
import { TIPOS_TAREA } from '@/features/laboratorio/etiquetas'
import { Celda, Fila, Tabla } from '@/features/laboratorio/Tabla'
import { formatDate } from '@/lib/format'
import type { Job } from '../types'
import { JobStatusBadge } from './job-status-badge'

export function JobsTable({ jobs }: { jobs: Job[] }) {
  if (jobs.length === 0)
    return <Vacio icono={ListChecksIcon} titulo="Aún no hay trabajos." descripcion="Los trabajos en segundo plano aparecerán aquí." />
  return (
    <Tabla titulo="Trabajos" columnas={['Trabajo', 'Tipo', 'Estado', 'Progreso', 'Creado']}>
      {jobs.map((job) => (
        <Fila key={job.id}>
          <Celda>
            <Link className="font-medium text-white hover:underline" to={`/jobs/${job.id}`}>
              {job.id.slice(0, 8)}
            </Link>
          </Celda>
          <Celda>{TIPOS_TAREA[job.type]}</Celda>
          <Celda>
            <JobStatusBadge status={job.status} />
          </Celda>
          <Celda className="w-40">
            <BarraProgreso valor={job.progress} etiqueta={`Progreso ${job.id.slice(0, 8)}`} />
          </Celda>
          <Celda>{formatDate(job.created_at)}</Celda>
        </Fila>
      ))}
    </Tabla>
  )
}
