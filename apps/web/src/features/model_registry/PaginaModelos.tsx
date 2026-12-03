import { useSesion } from '@/app/sesion'
import { AvisoSoloLectura } from '@/features/laboratorio/AvisoSoloLectura'
import { AvisoError, EstadoConsulta } from '@/features/laboratorio/EstadoConsulta'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { errorMessage } from '@/lib/errors'
import { ModelRegistryTable } from './components/model-registry-table'
import { useChangeStage, useModels } from './hooks/use-models'

export function PaginaModelos() {
  const { soloLectura } = useSesion()
  const models = useModels()
  const change = useChangeStage()
  return (
    <PaginaLab titulo="Registro de modelos" descripcion="Promueve o archiva versiones de modelos.">
      <div className="mb-8 space-y-4">
        {soloLectura ? <AvisoSoloLectura /> : null}
        <AvisoError mensaje={errorMessage(change.error)} />
      </div>
      <EstadoConsulta cargando={models.isPending} error={models.error} />
      {models.data ? (
        <ModelRegistryTable
          models={models.data}
          readOnly={soloLectura}
          onChangeStage={(modelId, version, action) => change.mutate({ modelId, version, action })}
        />
      ) : null}
    </PaginaLab>
  )
}
