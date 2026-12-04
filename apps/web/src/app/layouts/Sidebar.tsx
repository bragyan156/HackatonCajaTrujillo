import { useState } from 'react'
import { Link, NavLink } from 'react-router'
import { useSesion } from '@/app/sesion'
import { modulosDe } from '@/app/navegacion'
import type { Perfil } from '@/lib/api/types'
import type { ModuloNav } from '@/app/navegacion'
import logo from '@/assets/marca/cauce-logo.png'
import simbolo from '@/assets/marca/cauce-simbolo.png'

export function Sidebar() {
  const { perfil } = useSesion()
  const modulos = modulosDe(perfil.id)
  return <MenuEscritorio perfil={perfil} modulos={modulos} />
}

function MenuEscritorio({ perfil, modulos }: { perfil: Perfil; modulos: ModuloNav[] }) {
  const [encima, setEncima] = useState(false)
  const [focoTeclado, setFocoTeclado] = useState(false)
  const contraido = !encima && !focoTeclado

  return (
    <aside
      aria-label="Menú lateral"
      onPointerEnter={() => setEncima(true)}
      onPointerLeave={() => setEncima(false)}
      onPointerDown={() => setFocoTeclado(false)}
      onFocusCapture={(e) => setFocoTeclado(e.target.matches(':focus-visible'))}
      onBlurCapture={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setFocoTeclado(false)
      }}
      data-contraido={contraido}
      className={`sticky top-0 hidden h-dvh shrink-0 flex-col overflow-hidden border-r border-divisor bg-superficie-alta transition-[width] duration-[240ms] ease-[cubic-bezier(0.2,0.8,0.2,1)] motion-reduce:transition-none lg:flex ${
        contraido ? 'w-[72px]' : 'w-sidebar'
      }`}
    >
      <div className="h-header shrink-0">
        <Link to="/dashboard" aria-label="CAUCE, ir al resumen" className="relative flex h-full w-full items-center rounded-control">
          <img
            src={simbolo}
            alt={contraido ? 'CAUCE' : ''}
            aria-hidden={!contraido}
            className={`absolute left-[18px] h-9 w-auto max-w-none transition-[opacity,transform] duration-200 motion-reduce:transition-none ${contraido ? 'translate-x-0 opacity-100' : '-translate-x-2 opacity-0'}`}
          />
          <img
            src={logo}
            alt={contraido ? '' : 'CAUCE'}
            aria-hidden={contraido}
            className={`absolute left-5 h-12 w-auto max-w-none transition-[opacity,transform] duration-200 motion-reduce:transition-none ${contraido ? 'translate-x-2 opacity-0' : 'translate-x-0 opacity-100'}`}
          />
        </Link>
      </div>

      <nav id="navegacion-escritorio" aria-label="Módulos" className="flex-1 overflow-x-hidden overflow-y-auto px-3 py-5">
        <ul className="space-y-1">
          {modulos.map(({ ruta, etiqueta, icono: Icono }) => (
            <li key={ruta}>
              <NavLink
                to={ruta}
                aria-label={etiqueta}
                title={contraido ? etiqueta : undefined}
                className={({ isActive }) =>
                  `relative flex min-h-11 items-center rounded-control px-3 text-dato text-white transition-colors motion-reduce:transition-none ${
                    isActive
                      ? 'bg-hover font-medium before:absolute before:left-0 before:top-1/2 before:h-5 before:w-[3px] before:-translate-y-1/2 before:rounded-full before:bg-rojo'
                      : 'hover:bg-hover'
                  }`
                }
              >
                <Icono className="size-5 shrink-0" weight="duotone" aria-hidden />
                <span aria-hidden={contraido} className={`absolute left-11 whitespace-nowrap transition-[opacity,transform] duration-200 motion-reduce:transition-none ${contraido ? '-translate-x-1 opacity-0' : 'translate-x-0 opacity-100'}`}>{etiqueta}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      <div className="shrink-0 border-t border-divisor px-3 py-5">
        <div className="relative h-12">
          <span aria-hidden={!contraido} title={`${perfil.nombre} · ${perfil.cargo}`} className={`absolute left-0 flex size-11 items-center justify-center rounded-full bg-hover text-dato text-white transition-opacity duration-150 motion-reduce:transition-none ${contraido ? 'opacity-100' : 'opacity-0'}`}>
            {perfil.nombre.split(' ').map((n) => n[0]).join('')}
          </span>
          <div aria-hidden={contraido} className={`absolute left-2 whitespace-nowrap transition-[opacity,transform] duration-200 motion-reduce:transition-none ${contraido ? '-translate-x-1 opacity-0' : 'translate-x-0 opacity-100'}`}>
            <p className="text-dato font-medium text-white">{perfil.nombre}</p>
            <p className="mt-1 text-meta text-tinta-2">{perfil.cargo}</p>
          </div>
        </div>
      </div>
    </aside>
  )
}
