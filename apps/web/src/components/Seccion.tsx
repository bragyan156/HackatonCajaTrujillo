import { useId, type ReactNode } from 'react'

export function Encabezado({
  etiqueta,
  titulo,
  descripcion,
  acciones,
}: {
  etiqueta?: string
  titulo: string
  descripcion?: string
  acciones?: ReactNode
}) {
  return (
    <header className="pb-10">
      {etiqueta ? <p className="etiqueta mb-5 text-gris">{etiqueta}</p> : null}
      <div className="flex flex-wrap items-end justify-between gap-5">
        <div className="min-w-0">
          <h1 className="text-titulo text-balance text-tinta">
            {titulo}
          </h1>
          {descripcion ? (
            <p className="mt-3 max-w-[60ch] text-dato text-tinta-2">
              {descripcion}
            </p>
          ) : null}
        </div>
        {acciones ? <div className="flex max-w-full flex-wrap items-center gap-2">{acciones}</div> : null}
      </div>
    </header>
  )
}

export function Seccion({
  titulo,
  descripcion,
  acciones,
  children,
}: {
  titulo: string
  descripcion?: string
  acciones?: ReactNode
  children: ReactNode
}) {
  const idTitulo = useId()
  return (
    <section aria-labelledby={idTitulo} className="border-t border-divisor pt-6 pb-10">
      <div className="flex flex-wrap items-baseline justify-between gap-4 pb-6">
        <div className="min-w-0">
          <h2 id={idTitulo} className="text-subtitulo text-balance text-tinta">{titulo}</h2>
          {descripcion ? <p className="mt-1.5 text-dato text-gris">{descripcion}</p> : null}
        </div>
        {acciones}
      </div>
      {children}
    </section>
  )
}
