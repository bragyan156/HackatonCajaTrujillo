import { useState } from 'react'
import { Seccion } from '@/components/Seccion'
import { useSesion } from '@/app/sesion'
import { DatasetVersionPicker } from '@/features/dataset/components/dataset-version-picker'
import { useDatasets } from '@/features/dataset/hooks/use-datasets'
import { JobAcceptedNotice } from '@/features/job/components/job-link'
import { AvisoSoloLectura } from '@/features/laboratorio/AvisoSoloLectura'
import { AvisoError } from '@/features/laboratorio/EstadoConsulta'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { errorMessage } from '@/lib/errors'
import { PipelineBuilder } from './components/pipeline-builder'
import { RunCleaningForm } from './components/run-cleaning-form'
import { useCreatePipeline, usePipelines, useStartCleaningRun } from './hooks/use-cleaning'

export function PaginaLimpieza() {
  const { soloLectura } = useSesion()
  const datasets = useDatasets()
  const pipelines = usePipelines()
  const create = useCreatePipeline()
  const run = useStartCleaningRun()
  const [pipelineId, setPipelineId] = useState('')
  const [target, setTarget] = useState({ datasetId: '', versionId: '' })
  return (
    <PaginaLab titulo="Limpieza" descripcion="Arma un pipeline ordenado y ejecútalo sobre una versión de dataset.">
      {soloLectura ? (
        <Seccion titulo="Pipelines">
          <AvisoSoloLectura />
        </Seccion>
      ) : (
        <>
          <Seccion titulo="Constructor de pipeline">
            <PipelineBuilder
              datasets={datasets.data ?? []}
              onSave={async (pipeline) => {
                await create.mutateAsync(pipeline).catch(() => undefined)
              }}
            />
            <div className="mt-5">
              <AvisoError mensaje={errorMessage(create.error)} />
            </div>
          </Seccion>
          <Seccion titulo="Ejecutar pipeline">
            <div className="space-y-5">
              <RunCleaningForm
                pipelines={pipelines.data ?? []}
                pipelineId={pipelineId}
                onPipelineChange={setPipelineId}
                disabled={!pipelineId || !target.versionId || run.isPending}
                onRun={() => run.mutate({ pipeline_id: pipelineId, dataset_version_id: target.versionId })}
              >
                <DatasetVersionPicker
                  idPrefix="clean"
                  datasetId={target.datasetId}
                  versionId={target.versionId}
                  onChange={(datasetId, versionId) => setTarget({ datasetId, versionId })}
                />
              </RunCleaningForm>
              {run.data ? <JobAcceptedNotice jobId={run.data.job_id} /> : null}
              <AvisoError mensaje={errorMessage(run.error)} />
            </div>
          </Seccion>
        </>
      )}
    </PaginaLab>
  )
}
