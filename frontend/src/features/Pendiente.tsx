import { Link } from 'react-router-dom'
import { CompassIcon } from '@phosphor-icons/react'
import { Encabezado } from '@/components/Seccion'
import { Vacio } from '@/components/Estados'

/** Salida para direcciones que no existen en esta versión. */
export function Pendiente({ titulo }: { titulo: string }) {
  return (
    <div className="mx-auto max-w-5xl">
      <Encabezado titulo={titulo} />
      <div className="border border-divisor bg-superficie">
        <Vacio
          icono={CompassIcon}
          titulo="No encontramos esta página"
          descripcion="Revisa la dirección o vuelve al resumen para continuar con la cartera."
          accion={<Link to="/dashboard" className="inline-flex min-h-11 items-center rounded-control bg-rojo-hondo px-5 text-dato text-white hover:bg-rojo">Volver al resumen</Link>}
        />
      </div>
    </div>
  )
}
