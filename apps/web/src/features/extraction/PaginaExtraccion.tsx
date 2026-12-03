import { Seccion } from '@/components/Seccion'
import { useSesion } from '@/app/sesion'
import { useDatasets } from '@/features/dataset/hooks/use-datasets'
import { JobAcceptedNotice } from '@/features/job/components/job-link'
import { AvisoSoloLectura } from '@/features/laboratorio/AvisoSoloLectura'
import { AvisoError, EstadoConsulta } from '@/features/laboratorio/EstadoConsulta'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { useSources } from '@/features/source/hooks/use-sources'
import { errorMessage } from '@/lib/errors'
import { ExtractionRunsTable } from './components/extraction-runs-table'
import { StartExtractionForm } from './components/start-extraction-form'
import { useExtractions, useStartExtraction } from './hooks/use-extractions'

export function PaginaExtraccion() {
  const { soloLectura } = useSesion()
  const runs = useExtractions()
  const sources = useSources()
  const datasets = useDatasets()
  const start = useStartExtraction()
  return (
    <PaginaLab titulo="Extracción" descripcion="Trae datos crudos de una fuente a un dataset.">
      <Seccion titulo="Iniciar extracción">
        {soloLectura ? (
          <AvisoSoloLectura />
        ) : (
          <div className="space-y-5">
            <StartExtractionForm
              sources={sources.data ?? []}
              datasets={datasets.data ?? []}
              onSubmit={async (values) => {
                await start.mutateAsync(values).catch(() => undefined)
              }}
            />
            {start.data ? <JobAcceptedNotice jobId={start.data.job_id} /> : null}
            <AvisoError mensaje={errorMessage(start.error)} />
          </div>
        )}
      </Seccion>
      <Seccion titulo="Ejecuciones">
        <EstadoConsulta cargando={runs.isPending} error={runs.error} />
        {runs.data ? <ExtractionRunsTable runs={runs.data} /> : null}
      </Seccion>
    </PaginaLab>
  )
}
