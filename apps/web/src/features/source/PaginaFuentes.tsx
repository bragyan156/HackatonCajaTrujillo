import { Seccion } from '@/components/Seccion'
import { useSesion } from '@/app/sesion'
import { AvisoSoloLectura } from '@/features/laboratorio/AvisoSoloLectura'
import { EstadoConsulta } from '@/features/laboratorio/EstadoConsulta'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { errorMessage } from '@/lib/errors'
import { parseJsonObject } from '@/lib/json'
import { SourceForm } from './components/source-form'
import { SourceList } from './components/source-list'
import { useCreateSource, useSources } from './hooks/use-sources'

export function PaginaFuentes() {
  const { soloLectura } = useSesion()
  const sources = useSources()
  const create = useCreateSource()
  return (
    <PaginaLab titulo="Fuentes de datos" descripcion="Orígenes de datos registrados.">
      <Seccion titulo="Nueva fuente">
        {soloLectura ? (
          <AvisoSoloLectura />
        ) : (
          <SourceForm
            error={errorMessage(create.error)}
            onSubmit={async (values) => {
              await create
                .mutateAsync({
                  name: values.name,
                  type: values.type,
                  config: parseJsonObject(values.config),
                  ...(values.credentials.trim() ? { credentials: parseJsonObject(values.credentials) } : {}),
                })
                .catch(() => undefined)
            }}
          />
        )}
      </Seccion>
      <Seccion titulo="Fuentes registradas">
        <EstadoConsulta cargando={sources.isPending} error={sources.error} />
        {sources.data ? <SourceList sources={sources.data} /> : null}
      </Seccion>
    </PaginaLab>
  )
}
