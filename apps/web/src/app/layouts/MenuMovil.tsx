import { NavLink } from 'react-router'
import { PanelLateral } from '@/components/PanelLateral'
import { useSesion } from '@/app/sesion'
import { gruposDe } from '@/app/navegacion'

export function MenuMovil({ cerrar }: { cerrar: () => void }) {
  const { perfil } = useSesion()
  return (
    <PanelLateral titulo="CAUCE" subtitulo={perfil.cargo} cerrar={cerrar}>
      <nav aria-label="Menú móvil">
        {gruposDe(perfil.id).map(({ titulo, modulos }) => (
          <div key={titulo ?? 'principal'} className={titulo ? 'mt-6 border-t border-divisor pt-5' : ''}>
            {titulo ? <p className="etiqueta mb-3 text-gris">{titulo}</p> : null}
            <ul className="space-y-2">
              {modulos.map(({ ruta, etiqueta, icono: Icono }) => (
                <li key={ruta}>
                  <NavLink to={ruta} onClick={cerrar} className={({ isActive }) => `flex items-center gap-3 rounded-control p-3 text-white ${isActive ? 'bg-hover' : ''}`}>
                    <Icono className="size-5" aria-hidden />{etiqueta}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>
    </PanelLateral>
  )
}
