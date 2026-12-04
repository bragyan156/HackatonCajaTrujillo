import { useEffect, useId, useRef, type ReactNode } from 'react'
import { XIcon as X } from '@phosphor-icons/react'
import { Avatar } from './Avatar'

/** Dialog nativo: foco contenido, Escape para cerrar y retorno al disparador. */
export function PanelLateral({
  titulo,
  subtitulo,
  cerrar,
  children,
  modal = false,
  imagen,
  marca,
}: {
  titulo: string
  subtitulo?: string
  cerrar: () => void
  children: ReactNode
  modal?: boolean
  imagen?: string
  marca?: string
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const tituloId = useId()

  useEffect(() => {
    const dialog = ref.current!
    const anterior = document.activeElement as HTMLElement | null
    const overflow = document.body.style.overflow
    if (!dialog.open) dialog.showModal()
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = overflow
      anterior?.focus()
    }
  }, [])

  return (
    <dialog
      ref={ref}
      aria-labelledby={tituloId}
      onClose={cerrar}
      onClick={(e) => {
        if (e.target === e.currentTarget) ref.current?.close()
      }}
      className={`fixed overflow-y-auto border border-divisor bg-superficie-alta p-0 text-tinta backdrop:bg-black/75 backdrop:backdrop-blur-sm ${
        modal
          ? 'inset-0 m-auto max-h-[calc(100dvh-32px)] w-[calc(100%-32px)] max-w-2xl rounded-2xl'
          : 'panel-deslizante inset-y-0 right-0 left-auto m-0 h-dvh max-h-none w-full max-w-2xl'
      }`}
    >
      <div className="flex flex-col">
        <header className="sticky top-0 z-10 flex items-start justify-between gap-4 border-b border-divisor bg-superficie-alta px-5 py-6 sm:px-8">
          {marca ? <img src={marca} alt="" className="h-10 w-auto shrink-0" /> : null}
          {imagen ? <Avatar src={imagen} nombre={titulo} tamano={48} /> : null}
          <div className="min-w-0 flex-1">
            <h2 id={tituloId} className="text-subtitulo">{titulo}</h2>
            {subtitulo ? <p className="mt-2 text-dato text-tinta-2">{subtitulo}</p> : null}
          </div>
          <button type="button" aria-label="Cerrar panel" onClick={() => ref.current?.close()} className="rounded-control p-2 text-white hover:bg-hover">
            <X size={20} aria-hidden />
          </button>
        </header>
        <div className="flex-1 px-5 py-6 sm:px-8">{children}</div>
      </div>
    </dialog>
  )
}
