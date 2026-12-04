import type { Icon } from '@phosphor-icons/react'
import type { ReactNode } from 'react'
import logo from '@/assets/marca/cauce-logo.png'
import './cargando.css'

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
    <div className="flex min-h-72 flex-col items-center justify-center rounded-superficie border border-divisor bg-superficie/40 px-5 py-12 text-center sm:px-8">
      <span className="flex size-14 items-center justify-center rounded-full border border-divisor bg-superficie">
        <Icono className="size-7 text-gris" weight="duotone" aria-hidden />
      </span>
      <p className="mt-5 max-w-md text-cuerpo font-semibold text-balance text-tinta">{titulo}</p>
      <p className="mt-2 max-w-sm text-dato leading-relaxed text-pretty text-gris">{descripcion}</p>
      {accion ? <div className="mt-6 flex max-w-full flex-wrap justify-center gap-3">{accion}</div> : null}
    </div>
  )
}

export function Cargando({
  etiqueta = 'Cargando datos',
  pantallaCompleta = false,
}: {
  etiqueta?: string
  pantallaCompleta?: boolean
}) {
  return (
    <div
      className={`carga-cauce${pantallaCompleta ? ' carga-cauce--pantalla' : ''}`}
      role="status"
      aria-live="polite"
      aria-atomic="true"
    >
      <div className="carga-cauce__marca" aria-hidden="true">
        <div className="carga-cauce__logo">
          <img className="carga-cauce__base" src={logo} alt="" width="1366" height="379" />
          <img className="carga-cauce__revelado" src={logo} alt="" width="1366" height="379" aria-hidden="true" />
        </div>
        <span className="carga-cauce__entidad">Caja Trujillo</span>
      </div>
      <span className="carga-cauce__recorrido" aria-hidden="true">
        <span className="carga-cauce__trazo" />
      </span>
      <p className="carga-cauce__etiqueta">{etiqueta}</p>
    </div>
  )
}

/** El router también muestra la marca antes de cargar la primera ruta. */
export function CargaInicial() {
  return <Cargando pantallaCompleta />
}
