import { useId, useRef, type ReactNode } from 'react'

export function Pestanas({ etiqueta, items, valor, cambiar, children }: {
  etiqueta: string
  items: { id: string; titulo: string }[]
  valor: string
  cambiar: (id: string) => void
  children: ReactNode
}) {
  const id = useId()
  const refs = useRef<(HTMLButtonElement | null)[]>([])
  return (
    <div>
      <div role="tablist" aria-label={etiqueta} className="mb-7 flex gap-5 overflow-x-auto border-b border-divisor">
        {items.map((item, i) => (
          <button key={item.id} ref={(n) => { refs.current[i] = n }} id={`${id}-${item.id}`} role="tab" type="button" aria-selected={valor === item.id} aria-controls={`${id}-contenido`} tabIndex={valor === item.id ? 0 : -1}
            onClick={() => cambiar(item.id)}
            onKeyDown={(e) => {
              const next = e.key === 'ArrowRight' ? (i + 1) % items.length : e.key === 'ArrowLeft' ? (i + items.length - 1) % items.length : e.key === 'Home' ? 0 : e.key === 'End' ? items.length - 1 : -1
              if (next < 0) return
              e.preventDefault()
              cambiar(items[next]!.id)
              refs.current[next]?.focus()
            }}
            className={`min-h-11 shrink-0 border-b-2 px-1 pb-3 text-dato transition-colors ${valor === item.id ? 'border-rojo text-white' : 'border-transparent text-gris hover:text-white'}`}
          >{item.titulo}</button>
        ))}
      </div>
      <div role="tabpanel" id={`${id}-contenido`} aria-labelledby={`${id}-${valor}`}>{children}</div>
    </div>
  )
}
