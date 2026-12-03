import { DownloadSimpleIcon } from '@phosphor-icons/react'
import { Link } from 'react-router'
import { Vacio } from '@/components/Estados'
import { JobStatusBadge } from '@/features/job/components/job-status-badge'
import { Celda, Fila, Tabla } from '@/features/laboratorio/Tabla'
import type { ExtractionRun } from '../types'

export function ExtractionRunsTable({ runs }: { runs: ExtractionRun[] }) {
  if (runs.length === 0)
    return <Vacio icono={DownloadSimpleIcon} titulo="Aún no hay extracciones" descripcion="Inicia una para traer datos a un dataset." />
  return (
    <Tabla titulo="Ejecuciones de extracción" columnas={['Ejecución', 'Estado', 'Filas', 'Trabajo']}>
      {runs.map((run) => (
        <Fila key={run.id}>
          <Celda className="text-white">{run.id.slice(0, 8)}</Celda>
          <Celda>
            <JobStatusBadge status={run.status} />
          </Celda>
          <Celda>{run.row_count ?? '-'}</Celda>
          <Celda>
            {run.job_id ? (
              <Link className="text-white underline" to={`/jobs/${run.job_id}`}>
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
