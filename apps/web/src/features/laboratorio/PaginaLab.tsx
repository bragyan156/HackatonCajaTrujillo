import type { ReactNode } from 'react'
import { Encabezado } from '@/components/Seccion'

/** Page wrapper shared by the ML screens: same width and header as the CAUCE pages. */
export function PaginaLab({
  titulo,
  descripcion,
  etiqueta = 'Laboratorio ML',
  acciones,
  children,
}: {
  titulo: string
  descripcion?: string | undefined
  etiqueta?: string
  acciones?: ReactNode
  children: ReactNode
}) {
  return (
    <div className="mx-auto max-w-6xl">
      <Encabezado
        etiqueta={etiqueta}
        titulo={titulo}
        {...(descripcion ? { descripcion } : {})}
        {...(acciones ? { acciones } : {})}
      />
      {children}
    </div>
  )
}
