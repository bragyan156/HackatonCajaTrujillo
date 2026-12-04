import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { useAuth } from '@/features/auth/hooks/auth-context'
import { FormularioLogin } from './components/FormularioLogin'
import { FilesIcon, ChartLineUpIcon, IdentificationCardIcon } from '@phosphor-icons/react'
import logo from '@/assets/marca/cauce-logo.png'

/** Where to go after signing in: the path the guard captured, else the dashboard. */
function destino(state: unknown): string {
  const from = (state as { from?: unknown } | null)?.from
  return typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') && from !== '/login' ? from : '/dashboard'
}

function mensajeDeAcceso(error: unknown): string {
  const codigo = error instanceof Error && 'code' in error ? error.code : undefined
  if (codigo === 'invalid_credentials' || (error instanceof Error && error.message === 'Invalid login credentials')) {
    return 'El correo o la contraseña no coinciden. Revísalos e inténtalo de nuevo.'
  }
  if (codigo === 'email_not_confirmed') return 'Confirma tu correo antes de iniciar sesión.'
  if (codigo === 'over_request_rate_limit') return 'Intentaste entrar varias veces. Espera un momento y vuelve a probar.'
  return 'No pudimos iniciar sesión. Revisa tu conexión y vuelve a intentarlo.'
}

export function PaginaLogin() {
  const { session, loading, signIn } = useAuth()
  const navigate = useNavigate()
  const { state } = useLocation()
  const [error, setError] = useState<string>()
  if (session && !loading) return <Navigate to={destino(state)} replace />
  return (
    <main className="flex min-h-dvh items-center justify-center bg-fondo px-4 py-8 sm:px-6 sm:py-12">
      <div className="grid w-full max-w-5xl overflow-hidden rounded-superficie border border-divisor bg-superficie lg:grid-cols-2">
        <section aria-label="CAUCE, Caja Trujillo" className="flex flex-col border-b border-divisor bg-fondo p-7 sm:p-10 lg:border-r lg:border-b-0 lg:p-12">
          <img src={logo} alt="CAUCE" width="1366" height="379" className="h-auto w-44 sm:w-52" />
          <p className="mt-4 text-meta font-medium tracking-[0.2em] text-gris uppercase">Caja Trujillo</p>
          <div className="mt-16 hidden lg:block">
            <p className="max-w-sm font-titulo text-titulo font-semibold leading-snug text-tinta">Gestión de cartera y riesgos</p>
            <p className="mt-4 max-w-sm text-dato leading-relaxed text-tinta-2">Consulta tus clientes, revisa el pronóstico y registra evidencias desde el expediente.</p>
            <ul className="mt-10 space-y-6">
              <li className="flex items-center gap-4">
                <span className="flex size-11 shrink-0 items-center justify-center rounded-control border border-divisor bg-superficie"><FilesIcon size={22} aria-hidden className="text-tinta-2" /></span>
                <div><p className="text-dato font-medium text-tinta">Cartera</p><p className="mt-1 text-meta text-gris">Clientes y expedientes</p></div>
              </li>
              <li className="flex items-center gap-4">
                <span className="flex size-11 shrink-0 items-center justify-center rounded-control border border-divisor bg-superficie"><ChartLineUpIcon size={22} aria-hidden className="text-tinta-2" /></span>
                <div><p className="text-dato font-medium text-tinta">Riesgos</p><p className="mt-1 text-meta text-gris">Pronóstico por agencia</p></div>
              </li>
            </ul>
          </div>
        </section>
        <section aria-labelledby="titulo-login" className="flex flex-col justify-center p-7 sm:p-10 lg:p-12">
          <p className="etiqueta text-gris">Acceso a CAUCE</p>
          <h1 id="titulo-login" className="mt-3 text-titulo text-tinta">Iniciar sesión</h1>
          <p className="mt-3 text-dato leading-relaxed text-tinta-2">Usa tu cuenta de Caja Trujillo.</p>
          <div className="mt-8">
          <FormularioLogin
            error={error}
            onSubmit={async ({ email, password }) => {
              try {
                setError(undefined)
                await signIn(email, password)
                await navigate(destino(state), { replace: true })
              } catch (e) {
                setError(mensajeDeAcceso(e))
              }
            }}
          />
          </div>
          <p className="mt-7 flex items-start gap-2 border-t border-divisor pt-5 text-meta leading-relaxed text-gris">
            <IdentificationCardIcon size={18} className="mt-0.5 shrink-0" aria-hidden />
            Tu rol define las opciones que puedes usar.
          </p>
        </section>
      </div>
    </main>
  )
}
