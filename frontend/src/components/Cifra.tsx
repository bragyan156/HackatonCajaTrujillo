import type { ReactNode } from 'react'

export function Cifra({
  etiqueta,
  valor,
  nota,
  destacada = false,
  acento = false,
}: {
  etiqueta: string
  valor: ReactNode
  nota?: ReactNode
  destacada?: boolean
  acento?: boolean
}) {
  return (
    <div>
      <p className="etiqueta text-gris">{etiqueta}</p>
      <p
        className={`numero mt-3 break-words ${destacada ? 'text-display' : 'text-titulo'} ${
          acento ? 'text-rojo' : 'text-tinta'
        }`}
      >
        {valor}
      </p>
      {nota ? <p className="mt-2.5 text-meta text-gris">{nota}</p> : null}
    </div>
  )
}
