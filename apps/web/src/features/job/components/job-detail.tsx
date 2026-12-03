import { Seccion } from '@/components/Seccion'
import { AvisoError } from '@/features/laboratorio/EstadoConsulta'
import { BarraProgreso } from '@/features/laboratorio/BarraProgreso'
import { Bloque } from '@/features/laboratorio/Bloque'
import { TIPOS_TAREA } from '@/features/laboratorio/etiquetas'
import type { Job } from '../types'
import { JobStatusBadge } from './job-status-badge'

export function JobDetail({ job }: { job: Job }) {
  return (
    <Seccion titulo={`Trabajo de ${TIPOS_TAREA[job.type].toLocaleLowerCase('es')}`} acciones={<JobStatusBadge status={job.status} />}>
      <div className="space-y-6">
        <BarraProgreso valor={job.progress} etiqueta="Progreso del trabajo" />
        <AvisoError mensaje={job.error ?? undefined} />
        <div>
          <h3 className="mb-3 text-dato font-medium text-tinta">Registro</h3>
          <Bloque>{job.logs.length ? job.logs.join('\n') : 'Aún no hay registros.'}</Bloque>
        </div>
        {job.result ? (
          <div>
            <h3 className="mb-3 text-dato font-medium text-tinta">Resultado</h3>
            <Bloque>{JSON.stringify(job.result, null, 2)}</Bloque>
          </div>
        ) : null}
      </div>
    </Seccion>
  )
}
