import { NavLink } from 'react-router-dom'
import { PanelLateral } from '@/components/PanelLateral'
import { useSesion } from '@/app/sesion'
import { modulosDe } from '@/app/navegacion'

export function MenuMovil({ cerrar }: { cerrar: () => void }) {
  const { perfil } = useSesion()
  return (
    <PanelLateral titulo="CAUCE" subtitulo={perfil.cargo} cerrar={cerrar}>
      <nav aria-label="Menú móvil">
        <ul className="space-y-2">
          {modulosDe(perfil.id).map(({ ruta, etiqueta, icono: Icono }) => (
            <li key={ruta}>
              <NavLink to={ruta} onClick={cerrar} className={({ isActive }) => `flex items-center gap-3 rounded-control p-3 text-white ${isActive ? 'bg-hover' : ''}`}>
                <Icono className="size-5" aria-hidden />{etiqueta}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </PanelLateral>
  )
}
