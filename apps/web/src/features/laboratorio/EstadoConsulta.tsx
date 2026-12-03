import { WarningCircleIcon } from '@phosphor-icons/react'
import { Cargando } from '@/components/Estados'
import { errorMessage } from '@/lib/errors'

/** Loading and error state of a query; renders nothing once data is available. */
export function EstadoConsulta({ cargando, error }: { cargando: boolean; error: unknown }) {
  if (cargando) return <Cargando />
  if (error) return <AvisoError mensaje={errorMessage(error) ?? 'No se pudo cargar'} />
  return null
}

export function AvisoError({ mensaje }: { mensaje: string | undefined }) {
  if (!mensaje) return null
  return (
    <p role="alert" className="flex items-start gap-2 border border-critico px-3 py-2 text-dato text-critico">
      <WarningCircleIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
      {mensaje}
    </p>
  )
}
