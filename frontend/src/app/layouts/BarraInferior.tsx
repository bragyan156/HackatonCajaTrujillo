import { NavLink } from 'react-router-dom'
import { useSesion } from '@/app/sesion'
import { modulosDe } from '@/app/navegacion'

/** Barra inferior del celular. Solo los modulos marcados enMovil. */
export function BarraInferior() {
  const { perfil } = useSesion()
  const modulos = modulosDe(perfil.id).filter((m) => m.enMovil)

  return (
    <nav className="area-segura-inferior fixed inset-x-0 bottom-0 z-20 border-t border-divisor bg-superficie-alta lg:hidden">
      <ul className="flex">
        {modulos.map(({ ruta, etiqueta, icono: Icono }) => (
          <li key={ruta} className="flex-1">
            <NavLink
              to={ruta}
              className={({ isActive }) =>
                `relative flex flex-col items-center gap-1.5 py-3 transition-colors ${
                  isActive
                    ? 'text-tinta before:absolute before:inset-x-0 before:top-0 before:h-[3px] before:bg-rojo'
                    : 'text-gris'
                }`
              }
            >
              <Icono className="size-5" weight="duotone" aria-hidden />
              <span className="etiqueta">{etiqueta}</span>
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
