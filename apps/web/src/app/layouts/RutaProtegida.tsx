import { Navigate, Outlet, useLocation } from 'react-router'
import { Cargando } from '@/components/Estados'
import { useAuth } from '@/features/auth/hooks/auth-context'

/** Waits for the Supabase session; sends visitors without one to /login and back afterwards. */
export function RutaProtegida() {
  const { session, loading } = useAuth()
  const { pathname, search, hash } = useLocation()
  if (loading) return <Cargando etiqueta="Verificando sesión" pantallaCompleta />
  if (!session) return <Navigate to="/login" replace state={{ from: `${pathname}${search}${hash}` }} />
  return <Outlet />
}
