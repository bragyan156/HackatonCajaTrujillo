import { useState } from 'react'

/** Recurso inline; si la imagen falla, mostrar iniciales, nunca el icono roto. */
export function Avatar({ src, nombre, tamano = 44 }: { src: string; nombre: string; tamano?: number }) {
  const [fallido, setFallido] = useState<string | null>(null)
  const estilo = { width: tamano, height: tamano }

  if (!src || fallido === src) {
    return (
      <span aria-hidden className="inline-flex shrink-0 items-center justify-center rounded-xl bg-papel font-titulo text-dato font-semibold text-fondo" style={estilo}>
        {nombre.trim().split(/\s+/).map((parte) => parte[0]).slice(0, 2).join('')}
      </span>
    )
  }

  return <img src={src} alt="" width={tamano} height={tamano} onError={() => setFallido(src)} className="shrink-0 rounded-xl object-cover" style={estilo} />
}
