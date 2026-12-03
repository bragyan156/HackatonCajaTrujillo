import { Skeleton } from '@repo/ui'
import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '@/features/auth/hooks/auth-context'
import { AppShell } from './app-shell'

/** Redirects to /login without a session; otherwise renders the app shell around the child route. */
export function ProtectedLayout() {
  const { session, loading } = useAuth()
  const location = useLocation()
  if (loading) return <Skeleton className="m-8 h-24" />
  if (!session) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return (
    <AppShell>
      <Outlet />
    </AppShell>
  )
}
