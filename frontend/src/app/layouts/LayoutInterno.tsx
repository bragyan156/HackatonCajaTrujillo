import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useSesion } from '@/app/sesion'
import { Sidebar } from './Sidebar'
import { Header } from './Header'
import { BarraInferior } from './BarraInferior'
import { MenuMovil } from './MenuMovil'
import { useCallback, useEffect, useState } from 'react'
import { ProveedorOperaciones } from '@/app/operaciones'
import { Cargando } from '@/components/Estados'

/** Asesor y jefe de zona. Sidebar en escritorio, barra inferior en celular. */
export function LayoutInterno() {
  const { user, cargandoAuth } = useSesion()
  const [menuAbierto, setMenuAbierto] = useState(false)
  const cerrarMenu = useCallback(() => setMenuAbierto(false), [])
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo({ top: 0 }) }, [pathname])

  if (cargandoAuth) return <Cargando />
  if (!user) return <Navigate to="/login" replace />

  return (
    <ProveedorOperaciones>
      <div className="flex min-h-dvh bg-fondo">
        <Sidebar />
        <div className="flex min-w-0 flex-1 flex-col">
          <Header abrirMenu={() => setMenuAbierto(true)} />
          <main className="flex-1 px-4 pb-28 pt-8 lg:px-10 lg:pb-16">
            <Outlet />
          </main>
          <BarraInferior />
          {menuAbierto ? <MenuMovil cerrar={cerrarMenu} /> : null}
        </div>
      </div>
    </ProveedorOperaciones>
  )
}
