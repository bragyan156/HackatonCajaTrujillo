import { useState } from 'react'
import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
import { EstadoConsulta } from '@/features/laboratorio/EstadoConsulta'
import { ESTADOS_TAREA, TIPOS_TAREA } from '@/features/laboratorio/etiquetas'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { JobsTable } from './components/jobs-table'
import { useJobs } from './hooks/use-job'
import { JOB_STATUSES, JOB_TYPES, type JobStatus, type JobType } from './types'

export function PaginaTareas() {
  const [type, setType] = useState<JobType | ''>('')
  const [status, setStatus] = useState<JobStatus | ''>('')
  const jobs = useJobs({ type: type || undefined, status: status || undefined })
  return (
    <PaginaLab titulo="Trabajos" descripcion="Trabajo en segundo plano, actualizado automáticamente.">
      <div className="mb-8 grid max-w-xl gap-4 sm:grid-cols-2">
        <Campo id="jobs-type" etiqueta="Tipo">
          <SelectorNativo id="jobs-type" value={type} onChange={(e) => setType(e.target.value as JobType | '')}>
            <option value="">Todos</option>
            {JOB_TYPES.map((t) => (
              <option key={t} value={t}>
                {TIPOS_TAREA[t]}
              </option>
            ))}
          </SelectorNativo>
        </Campo>
        <Campo id="jobs-status" etiqueta="Estado">
          <SelectorNativo id="jobs-status" value={status} onChange={(e) => setStatus(e.target.value as JobStatus | '')}>
            <option value="">Todos</option>
            {JOB_STATUSES.map((s) => (
              <option key={s} value={s}>
                {ESTADOS_TAREA[s]}
              </option>
            ))}
          </SelectorNativo>
        </Campo>
      </div>
      <EstadoConsulta cargando={jobs.isPending} error={jobs.error} />
      {jobs.data ? <JobsTable jobs={jobs.data} /> : null}
    </PaginaLab>
  )
}
