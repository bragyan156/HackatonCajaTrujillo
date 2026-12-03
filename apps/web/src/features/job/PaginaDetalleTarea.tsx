import { useParams } from 'react-router'
import { EstadoConsulta } from '@/features/laboratorio/EstadoConsulta'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { JobDetail } from './components/job-detail'
import { useJob } from './hooks/use-job'

export function PaginaDetalleTarea() {
  const { jobId } = useParams()
  const job = useJob(jobId)
  return (
    <PaginaLab titulo="Trabajo" descripcion={jobId}>
      <EstadoConsulta cargando={job.isPending} error={job.error} />
      {job.data ? <JobDetail job={job.data} /> : null}
    </PaginaLab>
  )
}
