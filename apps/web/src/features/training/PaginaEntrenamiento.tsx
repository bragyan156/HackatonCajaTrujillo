import { useState } from 'react'
import { Seccion } from '@/components/Seccion'
import { useSesion } from '@/app/sesion'
import { DatasetVersionPicker } from '@/features/dataset/components/dataset-version-picker'
import { JobAcceptedNotice } from '@/features/job/components/job-link'
import { AvisoSoloLectura } from '@/features/laboratorio/AvisoSoloLectura'
import { AvisoError, EstadoConsulta } from '@/features/laboratorio/EstadoConsulta'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { errorMessage } from '@/lib/errors'
import { parseJsonObject } from '@/lib/json'
import { StartTrainingForm } from './components/start-training-form'
import { TrainingJobsTable } from './components/training-jobs-table'
import { useStartTraining, useTrainingJobs } from './hooks/use-training'

export function PaginaEntrenamiento() {
  const { soloLectura } = useSesion()
  const jobs = useTrainingJobs()
  const start = useStartTraining()
  const [target, setTarget] = useState({ datasetId: '', versionId: '' })
  return (
    <PaginaLab titulo="Entrenamiento" descripcion="Entrena un modelo sobre una versión de dataset.">
      <Seccion titulo="Nuevo entrenamiento">
        {soloLectura ? (
          <AvisoSoloLectura />
        ) : (
          <div className="space-y-5">
            <StartTrainingForm
              disabled={!target.versionId}
              onSubmit={async (values) => {
                await start
                  .mutateAsync({
                    dataset_version_id: target.versionId,
                    target_column: values.target_column,
                    algorithm: values.algorithm,
                    hyperparameters: parseJsonObject(values.hyperparameters),
                  })
                  .catch(() => undefined)
              }}
            >
              <DatasetVersionPicker
                idPrefix="train"
                datasetId={target.datasetId}
                versionId={target.versionId}
                onChange={(datasetId, versionId) => setTarget({ datasetId, versionId })}
              />
            </StartTrainingForm>
            {start.data ? <JobAcceptedNotice jobId={start.data.job_id} /> : null}
            <AvisoError mensaje={errorMessage(start.error)} />
          </div>
        )}
      </Seccion>
      <Seccion titulo="Entrenamientos">
        <EstadoConsulta cargando={jobs.isPending} error={jobs.error} />
        {jobs.data ? <TrainingJobsTable jobs={jobs.data} /> : null}
      </Seccion>
    </PaginaLab>
  )
}
