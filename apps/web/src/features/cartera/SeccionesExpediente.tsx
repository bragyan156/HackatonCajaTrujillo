import { useCallback, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from 'react'

const SECCIONES = [
  { id: 'negocio', titulo: 'Negocio' },
  { id: 'deuda', titulo: 'Deuda' },
  { id: 'riesgo', titulo: 'Riesgo' },
  { id: 'gestion', titulo: 'Gestión' },
] as const

function validarSeccion(id: string | null): string {
  return SECCIONES.some((s) => s.id === id) ? id! : 'negocio'
}

/** Índice de un documento continuo: desplaza, no oculta ni desmonta secciones. */
export function SeccionesExpediente({ prefijo, inicio, solicitud, enPanel, children }: {
  prefijo: string
  inicio: string | null
  solicitud?: string | null
  enPanel: boolean
  children: ReactNode
}) {
  const indice = useRef<HTMLElement>(null)
  const contenedor = useRef<HTMLDivElement>(null)
  const raiz = useRef<HTMLElement | null>(null)
  const destino = useRef<string | null>(null)
  const [activa, setActiva] = useState(() => validarSeccion(inicio))

  useLayoutEffect(() => {
    raiz.current = contenedor.current?.closest<HTMLElement>('[data-panel-scroll]') ?? null
    if (raiz.current) raiz.current.scrollTop = 0
  }, [])

  const ir = useCallback((id: string, suave = true) => {
    const seccion = document.getElementById(`${prefijo}-${id}`)
    const nav = indice.current
    if (!seccion || !nav) return
    const root = raiz.current
    const margenSuperior = Number.parseFloat(getComputedStyle(nav).top) || 0
    const desplazamiento = root?.scrollTop ?? window.scrollY
    const origen = root?.getBoundingClientRect().top ?? 0
    const separacion = id === 'negocio' ? 0 : 16
    const top = Math.max(0, desplazamiento + seccion.getBoundingClientRect().top - origen - margenSuperior - nav.getBoundingClientRect().height - separacion)
    const reducido = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
    destino.current = id
    setActiva(id)
    const opciones: ScrollToOptions = { top, behavior: suave && !reducido ? 'smooth' : 'auto' }
    if (root) {
      if (root.scrollTo) root.scrollTo(opciones)
      else root.scrollTop = top
    } else window.scrollTo(opciones)
  }, [prefijo])

  useEffect(() => {
    if (inicio) ir(validarSeccion(inicio), false)
  }, [inicio, solicitud, ir])

  useEffect(() => {
    const root = raiz.current
    const objetivo = root ?? window
    let frame: number | undefined

    function actualizar() {
      frame = undefined
      const nav = indice.current
      // Sin geometría (p. ej. jsdom), conserva la selección explícita.
      if (!nav?.getClientRects().length) return
      const linea = nav.getBoundingClientRect().bottom + 20
      const secciones = SECCIONES.map((s) => ({ id: s.id, elemento: document.getElementById(`${prefijo}-${s.id}`) }))
      let siguiente: string = SECCIONES[0].id
      for (const s of secciones) {
        if (s.elemento && s.elemento.getBoundingClientRect().top <= linea) siguiente = s.id
      }
      const altoTotal = root?.scrollHeight ?? document.documentElement.scrollHeight
      const altoVisible = root?.clientHeight ?? window.innerHeight
      const posicion = root?.scrollTop ?? window.scrollY
      const alFinal = altoTotal > altoVisible && posicion + altoVisible >= altoTotal - 3
      if (alFinal) siguiente = 'gestion'
      if (destino.current) {
        const solicitado = document.getElementById(`${prefijo}-${destino.current}`)
        const alineacion = destino.current === 'negocio' ? linea - 20 : linea - 4
        if (solicitado && Math.abs(solicitado.getBoundingClientRect().top - alineacion) > 4 && !(alFinal && destino.current === 'gestion')) return
        destino.current = null
      }
      setActiva(siguiente)
    }

    function programar() {
      frame ??= requestAnimationFrame(actualizar)
    }
    function liberar() { destino.current = null }
    function teclado(e: KeyboardEvent) {
      if (indice.current?.contains(e.target as Node)) return
      if (['ArrowDown', 'ArrowUp', 'PageDown', 'PageUp', 'Home', 'End', ' '].includes(e.key)) liberar()
    }
    function terminar() { liberar(); programar() }

    objetivo.addEventListener('scroll', programar, { passive: true })
    objetivo.addEventListener('scrollend', terminar)
    objetivo.addEventListener('wheel', liberar, { passive: true })
    objetivo.addEventListener('pointerdown', liberar, { passive: true })
    document.addEventListener('keydown', teclado)
    window.addEventListener('resize', programar)
    const observador = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(programar)
    if (contenedor.current) observador?.observe(contenedor.current)
    if (indice.current) observador?.observe(indice.current)
    programar()
    return () => {
      objetivo.removeEventListener('scroll', programar)
      objetivo.removeEventListener('scrollend', terminar)
      objetivo.removeEventListener('wheel', liberar)
      objetivo.removeEventListener('pointerdown', liberar)
      document.removeEventListener('keydown', teclado)
      window.removeEventListener('resize', programar)
      observador?.disconnect()
      if (frame !== undefined) cancelAnimationFrame(frame)
    }
  }, [prefijo])

  return (
    <div ref={contenedor} className={`expediente-continuo${enPanel ? ' expediente-continuo--panel' : ''}`}>
      <nav ref={indice} aria-label="Secciones del expediente" className="expediente-indice" style={{ top: enPanel ? 0 : 'var(--spacing-header)' }}>
        <div className="flex gap-1 overflow-x-auto py-1">
          {SECCIONES.map((s) => (
            <a
              key={s.id}
              href={`#${prefijo}-${s.id}`}
              aria-current={activa === s.id ? 'location' : undefined}
              onClick={(e) => {
                if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || e.button !== 0) return
                e.preventDefault()
                ir(s.id)
              }}
              className={`flex min-h-12 shrink-0 items-center justify-center rounded-t-control border-b-2 px-3 text-dato transition-colors duration-150 motion-reduce:transition-none sm:px-4 ${activa === s.id ? 'border-rojo bg-hover/50 font-medium text-white' : 'border-transparent text-tinta-2 hover:bg-hover/30 hover:text-white'}`}
            >
              {s.titulo}
            </a>
          ))}
        </div>
      </nav>
      {children}
    </div>
  )
}
