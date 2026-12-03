import { useState } from 'react'
import { NavLink } from 'react-router'
import { useSesion } from '@/app/sesion'
import { gruposDe } from '@/app/navegacion'
import type { Perfil } from '@/lib/api/types'

export function Sidebar() {
  const { perfil } = useSesion()
  return <MenuEscritorio perfil={perfil} grupos={gruposDe(perfil.id)} />
}

function MenuEscritorio({ perfil, grupos }: { perfil: Perfil; grupos: ReturnType<typeof gruposDe> }) {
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
        <span aria-label="CAUCE" className="font-titulo text-subtitulo font-bold text-white">{contraido ? 'C' : 'CAUCE'}</span>
      </div>

      <nav id="navegacion-escritorio" aria-label="Módulos" className="flex-1 overflow-y-auto px-3 py-5">
        {grupos.map(({ titulo, modulos }, g) => (
          <div key={titulo ?? 'principal'} className={g > 0 ? 'mt-5 border-t border-divisor pt-5' : ''}>
            {titulo ? (
              <p className={contraido ? 'sr-only' : 'etiqueta mb-2 px-3 text-gris'}>{titulo}</p>
            ) : null}
            <ul className="space-y-1" {...(titulo ? { 'aria-label': titulo } : {})}>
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
          </div>
        ))}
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
