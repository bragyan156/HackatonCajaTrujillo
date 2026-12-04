import { Outlet, useLocation } from 'react-router'
import { ProveedorSesion } from '@/app/sesion'
import { Sidebar } from './Sidebar'
import { Header } from './Header'
import { BarraInferior } from './BarraInferior'
import { MenuMovil } from './MenuMovil'
import { useCallback, useEffect, useState } from 'react'
import { ProveedorOperaciones } from '@/app/operaciones'

/** Asesor y jefe de zona. Sidebar en escritorio, barra inferior en celular. */
export function LayoutInterno() {
  const [menuAbierto, setMenuAbierto] = useState(false)
  const cerrarMenu = useCallback(() => setMenuAbierto(false), [])
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo({ top: 0 }) }, [pathname])
  return (
    <ProveedorSesion>
      <ProveedorOperaciones>
      <div className="flex min-h-dvh bg-fondo">
        <a
          href="#contenido-principal"
          className="sr-only z-50 rounded-control border border-divisor-alto bg-superficie px-5 py-3 text-dato text-tinta focus:not-sr-only focus:fixed focus:top-4 focus:left-4"
        >
          Ir al contenido
        </a>
        <Sidebar />
        <div className="flex min-w-0 flex-1 flex-col">
          <Header abrirMenu={() => setMenuAbierto(true)} />
          <main id="contenido-principal" tabIndex={-1} className="min-w-0 flex-1 px-4 pb-[calc(7rem+env(safe-area-inset-bottom))] pt-8 lg:px-10 lg:pb-16">
            <div key={pathname} className="vista-suave"><Outlet /></div>
          </main>
          <BarraInferior />
          {menuAbierto ? <MenuMovil cerrar={cerrarMenu} /> : null}
        </div>
      </div>
      </ProveedorOperaciones>
    </ProveedorSesion>
  )
}
