import { WrenchIcon as Construction } from '@phosphor-icons/react'
import { Encabezado } from '@/components/Seccion'
import { Vacio } from '@/components/Estados'

/** Marcador de modulo pendiente. Se reemplaza al construir cada vista. */
export function Pendiente({ titulo, paso }: { titulo: string; paso: string }) {
  return (
    <div className="mx-auto max-w-5xl">
      <Encabezado titulo={titulo} />
      <div className="border border-divisor bg-superficie">
        <Vacio
          icono={Construction}
          titulo="Módulo por construir"
          descripcion={`Esta vista se arma en el ${paso} del plan, después de validar la propuesta visual.`}
        />
      </div>
    </div>
  )
}
