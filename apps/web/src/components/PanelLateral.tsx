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
  insignias,
}: {
  titulo: string
  subtitulo?: string
  cerrar: () => void
  children: ReactNode
  modal?: boolean
  imagen?: string
  marca?: string
  insignias?: ReactNode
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
      className={`fixed overflow-hidden border border-divisor bg-superficie-alta p-0 text-tinta backdrop:bg-black/75 backdrop:backdrop-blur-sm ${
        modal
          ? 'panel-modal inset-0 m-auto max-h-[calc(100dvh-32px)] w-[calc(100%-32px)] max-w-2xl rounded-2xl'
          : 'panel-deslizante inset-y-0 right-0 left-auto m-0 h-dvh max-h-none w-full max-w-2xl'
      }`}
    >
      <div className={`flex min-h-0 flex-col ${modal ? 'max-h-[calc(100dvh-32px)]' : 'h-full'}`}>
        <header className="z-30 flex shrink-0 items-start justify-between gap-4 border-b border-divisor bg-superficie-alta px-5 py-5 sm:px-8">
          {marca ? <img src={marca} alt="" className="h-10 w-auto shrink-0" /> : null}
          {imagen ? <Avatar src={imagen} nombre={titulo} tamano={48} /> : null}
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
              <h2 id={tituloId} className="text-subtitulo">{titulo}</h2>
              {insignias ? <div className="flex flex-wrap items-center gap-3">{insignias}</div> : null}
            </div>
            {subtitulo ? <p className="mt-2 text-dato text-tinta-2">{subtitulo}</p> : null}
          </div>
          <button type="button" aria-label="Cerrar panel" onClick={() => ref.current?.close()} className="flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-control text-white transition-colors hover:bg-hover motion-reduce:transition-none">
            <X size={20} aria-hidden />
          </button>
        </header>
        <div data-panel-scroll className="min-h-0 flex-1 overflow-y-auto overscroll-y-contain px-5 pb-6 [scrollbar-gutter:stable] sm:px-8">
          <div className="pt-6">{children}</div>
        </div>
      </div>
    </dialog>
  )
}
