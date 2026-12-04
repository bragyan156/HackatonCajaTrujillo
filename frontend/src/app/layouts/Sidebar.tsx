import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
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
      className={`sticky top-0 hidden h-dvh shrink-0 flex-col border-r border-divisor bg-superficie-alta transition-[width] duration-200 motion-reduce:transition-none lg:flex ${
        contraido ? 'w-[72px]' : 'w-sidebar'
      }`}
    >
      <div className={`flex h-header shrink-0 items-center ${contraido ? 'justify-center' : 'px-5'}`}>
        <Link to="/dashboard" aria-label="CAUCE, ir al resumen" className="inline-flex items-center rounded-control">
          <img
            src={contraido ? simbolo : logo}
            alt="CAUCE"
            className={contraido ? 'h-9 w-auto' : 'h-12 w-auto'}
          />
        </Link>
      </div>

      <nav id="navegacion-escritorio" aria-label="Módulos" className="flex-1 overflow-y-auto px-3 py-5">
        <ul className="space-y-1">
          {modulos.map(({ ruta, etiqueta, icono: Icono }) => (
            <li key={ruta}>
              <NavLink
                to={ruta}
                aria-label={etiqueta}
                title={contraido ? etiqueta : undefined}
                className={({ isActive }) =>
                  `relative flex min-h-11 items-center gap-3 rounded-control text-dato text-white transition-colors ${
                    contraido ? 'justify-center' : 'px-3'
                  } ${
                    isActive
                      ? 'bg-hover font-medium before:absolute before:left-0 before:top-1/2 before:h-5 before:w-[3px] before:-translate-y-1/2 before:rounded-full before:bg-rojo'
                      : 'hover:bg-hover'
                  }`
                }
              >
                <Icono className="size-5 shrink-0" weight="duotone" aria-hidden />
                {!contraido ? etiqueta : null}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      <div className={`border-t border-divisor py-5 ${contraido ? 'px-3' : 'px-5'}`}>
        {contraido ? (
          <span title={`${perfil.nombre} · ${perfil.cargo}`} className="flex size-11 items-center justify-center rounded-full bg-hover text-dato text-white">
            {perfil.nombre.split(' ').map((n) => n[0]).join('')}
          </span>
        ) : (
          <>
            <p className="text-dato font-medium text-white">{perfil.nombre}</p>
            <p className="mt-1 text-meta text-tinta-2">{perfil.cargo}</p>
          </>
        )}
      </div>
    </aside>
  )
}
