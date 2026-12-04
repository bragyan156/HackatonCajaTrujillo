import { WarningCircleIcon } from '@phosphor-icons/react'
import { ApiError } from '@repo/api-client'
import { createContext, useContext, useMemo, type ReactNode } from 'react'
import { Boton } from '@/components/Boton'
import { Cargando, Vacio } from '@/components/Estados'
import { useAuth } from '@/features/auth/hooks/auth-context'
import { useMe } from '@/features/auth/hooks/use-me'
import { cargarPortafolio, escenarioDe } from '@/features/portfolio/cargar'
import { usePortfolioData } from '@/features/portfolio/hooks/use-portfolio'
import type { Me } from '@/features/auth/api/me-api'
import type { Escenario, Perfil } from '@/lib/api/types'
import { env } from '@/lib/env'
import { ESCENARIOS } from '@/lib/mock/escenarios'
import { PERFILES } from '@/lib/mock/perfiles'

export type Rol = Me['role']

interface SesionValor {
  /** Mock identity that keeps the demo modules populated (they filter data by its name). */
  perfil: Perfil
  /** Real email of the signed-in Supabase user. */
  email: string
  /** Real role returned by `/api/v1/me`. */
  rol: Rol
  /** True for `viewer`: the UI must not offer write actions. */
  soloLectura: boolean
  escenario: Escenario
}

const SesionContexto = createContext<SesionValor | null>(null)

const ESCENARIO_INICIAL = ESCENARIOS[0] as Escenario

/** admin -> jefe de zona; analyst and viewer -> asesor (viewer is read-only). */
function perfilDe(rol: Rol): Perfil {
  return rol === 'admin' ? PERFILES.jefe : PERFILES.asesor
}

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const me = useMe()
  const { signOut } = useAuth()
  const usuario = me.data
  // Synthetic portfolio + model forecast from the API (database). Without it the app shows an
  // error; only tests fall back to the bundled sample data (env.datosDeEjemplo).
  const portafolio = usePortfolioData(Boolean(usuario))
  const perfilApi = useMemo(
    () => (portafolio.data ? cargarPortafolio(portafolio.data) : null),
    [portafolio.data],
  )
  const escenarioApi = useMemo(
    () =>
      portafolio.data ? escenarioDe(portafolio.data.workspace, portafolio.data.monitor) : null,
    [portafolio.data],
  )

  const valor = useMemo<SesionValor | null>(() => {
    if (!usuario) return null
    return {
      perfil: perfilApi ?? perfilDe(usuario.role),
      email: usuario.email ?? '',
      rol: usuario.role,
      // Fail closed: only roles known to write get write actions.
      soloLectura: usuario.role !== 'admin' && usuario.role !== 'analyst',
      escenario: escenarioApi ?? ESCENARIO_INICIAL,
    }
  }, [usuario, perfilApi, escenarioApi])

  if (me.isError) {
    const sesionRechazada = me.error instanceof ApiError && me.error.status === 401
    return (
      <main className="grid min-h-dvh place-items-center bg-fondo px-4 py-8">
        <div className="w-full max-w-lg">
          <Vacio
            icono={WarningCircleIcon}
            titulo={sesionRechazada ? 'Tu sesión no es válida' : 'No pudimos cargar tu perfil'}
            descripcion={sesionRechazada ? 'Cierra sesión y vuelve a entrar con tu cuenta.' : 'Revisa tu conexión e inténtalo de nuevo.'}
            accion={
              <div className="flex flex-wrap justify-center gap-3">
                <Boton onClick={() => void me.refetch()}>Reintentar</Boton>
                <Boton variante={sesionRechazada ? 'principal' : 'discreto'} onClick={() => void signOut()}>
                  Cerrar sesión
                </Boton>
              </div>
            }
          />
        </div>
      </main>
    )
  }
  if (!valor) return <Cargando etiqueta="Cargando tu perfil" pantallaCompleta />
  if (portafolio.isPending) return <Cargando etiqueta="Cargando la cartera" pantallaCompleta />
  if (portafolio.isError && !env.datosDeEjemplo) {
    return (
      <main className="grid min-h-dvh place-items-center bg-fondo px-4 py-8">
        <div className="w-full max-w-lg">
          <Vacio
            icono={WarningCircleIcon}
            titulo="No pudimos cargar la cartera"
            descripcion="La cartera y el pronóstico salen de la base de datos. Revisa que la API esté encendida e inténtalo de nuevo."
            accion={
              <div className="flex flex-wrap justify-center gap-3">
                <Boton onClick={() => void portafolio.refetch()}>Reintentar</Boton>
                <Boton variante="discreto" onClick={() => void signOut()}>
                  Cerrar sesión
                </Boton>
              </div>
            }
          />
        </div>
      </main>
    )
  }
  return <SesionContexto.Provider value={valor}>{children}</SesionContexto.Provider>
}

export function useSesion() {
  const valor = useContext(SesionContexto)
  if (!valor) throw new Error('useSesion necesita estar dentro de ProveedorSesion')
  return valor
}
