import { Seccion } from '@/components/Seccion'
import { useSesion } from '@/app/sesion'
import { AvisoSoloLectura } from '@/features/laboratorio/AvisoSoloLectura'
import { EstadoConsulta } from '@/features/laboratorio/EstadoConsulta'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { errorMessage } from '@/lib/errors'
import { CreateDatasetForm } from './components/create-dataset-form'
import { DatasetList } from './components/dataset-list'
import { useCreateDataset, useDatasets } from './hooks/use-datasets'

export function PaginaDatasets() {
  const { soloLectura } = useSesion()
  const datasets = useDatasets()
  const create = useCreateDataset()
  return (
    <PaginaLab titulo="Datasets" descripcion="Conjuntos de datos versionados e inmutables.">
      <Seccion titulo="Nuevo dataset">
        {soloLectura ? (
          <AvisoSoloLectura />
        ) : (
          <CreateDatasetForm
            error={errorMessage(create.error)}
            onSubmit={async ({ name, description }) => {
              await create
                .mutateAsync({ name, ...(description ? { description } : {}) })
                .catch(() => undefined)
            }}
          />
        )}
      </Seccion>
      <Seccion titulo="Datasets registrados">
        <EstadoConsulta cargando={datasets.isPending} error={datasets.error} />
        {datasets.data ? <DatasetList datasets={datasets.data} /> : null}
      </Seccion>
    </PaginaLab>
  )
}
