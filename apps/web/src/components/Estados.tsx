import type { Icon } from '@phosphor-icons/react'
import type { ReactNode } from 'react'

export function Vacio({
  icono: Icono,
  titulo,
  descripcion,
  accion,
}: {
  icono: Icon
  titulo: string
  descripcion: string
  accion?: ReactNode
}) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-20 text-center">
      <Icono className="size-6 text-gris" weight="duotone" aria-hidden />
      <p className="mt-4 text-cuerpo font-medium text-tinta">{titulo}</p>
      <p className="mt-2 max-w-sm text-dato text-gris">{descripcion}</p>
      {accion ? <div className="mt-6">{accion}</div> : null}
    </div>
  )
}

export function Cargando({ etiqueta = 'Cargando datos' }: { etiqueta?: string }) {
  return (
    <div className="etiqueta flex items-center gap-3 px-6 py-20 text-gris" role="status">
      <span className="size-2 animate-pulse bg-rojo" aria-hidden />
      {etiqueta}
    </div>
  )
}
