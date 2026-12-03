import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { useAuth } from '@/features/auth/hooks/auth-context'
import { errorMessage } from '@/lib/errors'
import { FormularioLogin } from './components/FormularioLogin'

/** Where to go after signing in: the path the guard captured, else the dashboard. */
function destino(state: unknown): string {
  const from = (state as { from?: unknown } | null)?.from
  return typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') && from !== '/login' ? from : '/dashboard'
}

export function PaginaLogin() {
  const { session, loading, signIn } = useAuth()
  const navigate = useNavigate()
  const { state } = useLocation()
  const [error, setError] = useState<string>()
  if (session && !loading) return <Navigate to={destino(state)} replace />
  return (
    <main className="flex min-h-dvh items-center justify-center bg-fondo px-4 py-10">
      <div className="w-full max-w-sm">
        <p className="font-titulo text-subtitulo font-bold tracking-tight text-tinta">CAUCE</p>
        <p className="etiqueta mt-1 text-gris">Caja Trujillo</p>
        <h1 className="mt-10 text-titulo text-tinta">Iniciar sesión</h1>
        <p className="mt-3 text-dato text-tinta-2">Usa tu cuenta de Caja Trujillo.</p>
        <div className="mt-8 border border-divisor bg-superficie p-6">
          <FormularioLogin
            error={error}
            onSubmit={async ({ email, password }) => {
              try {
                setError(undefined)
                await signIn(email, password)
                await navigate(destino(state), { replace: true })
              } catch (e) {
                setError(errorMessage(e))
              }
            }}
          />
        </div>
      </div>
    </main>
  )
}
