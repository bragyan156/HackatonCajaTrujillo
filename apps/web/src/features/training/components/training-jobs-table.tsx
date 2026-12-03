import { BrainIcon } from '@phosphor-icons/react'
import { Link } from 'react-router'
import { Vacio } from '@/components/Estados'
import { JobStatusBadge } from '@/features/job/components/job-status-badge'
import { Celda, Fila, Tabla } from '@/features/laboratorio/Tabla'
import type { TrainingJob } from '../types'

export function TrainingJobsTable({ jobs }: { jobs: TrainingJob[] }) {
  if (jobs.length === 0)
    return <Vacio icono={BrainIcon} titulo="Aún no hay entrenamientos" descripcion="Inicia uno sobre una versión de dataset." />
  return (
    <Tabla titulo="Entrenamientos" columnas={['Algoritmo', 'Objetivo', 'Estado', 'Métricas', 'Trabajo']}>
      {jobs.map((job) => (
        <Fila key={job.id}>
          <Celda className="text-white">{job.algorithm}</Celda>
          <Celda>{job.target_column}</Celda>
          <Celda>
            <JobStatusBadge status={job.status} />
          </Celda>
          <Celda>{job.metrics ? JSON.stringify(job.metrics) : '-'}</Celda>
          <Celda>
            {job.job_id ? (
              <Link className="text-white underline" to={`/jobs/${job.job_id}`}>
                Ver tarea
              </Link>
            ) : (
              '-'
            )}
          </Celda>
        </Fila>
      ))}
    </Tabla>
  )
}
