import { WarningCircleIcon } from '@phosphor-icons/react'
import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'
import { Boton } from '@/components/Boton'
import { Cargando, Vacio } from '@/components/Estados'
import { useAuth } from '@/features/auth/hooks/auth-context'
import { useMe } from '@/features/auth/hooks/use-me'
import type { Me } from '@/features/auth/api/me-api'
import type { Escenario, Perfil } from '@/lib/api/types'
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
  cambiarEscenario: (id: string) => void
  escenarios: Escenario[]
}

const SesionContexto = createContext<SesionValor | null>(null)

const CLAVE_ESCENARIO = 'cauce.escenario.v1'
const ESCENARIO_INICIAL = ESCENARIOS[0] as Escenario

function escenarioGuardado(): string {
  try {
    const id = localStorage.getItem(CLAVE_ESCENARIO)
    return ESCENARIOS.some((e) => e.id === id) && id ? id : ESCENARIO_INICIAL.id
  } catch {
    return ESCENARIO_INICIAL.id
  }
}

/** admin -> jefe de zona; analyst and viewer -> asesor (viewer is read-only). */
function perfilDe(rol: Rol): Perfil {
  return rol === 'admin' ? PERFILES.jefe : PERFILES.asesor
}

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const me = useMe()
  const { signOut } = useAuth()
  const [escenarioId, setEscenarioId] = useState(escenarioGuardado)
  const usuario = me.data

  const valor = useMemo<SesionValor | null>(() => {
    if (!usuario) return null
    return {
      perfil: perfilDe(usuario.role),
      email: usuario.email ?? '',
      rol: usuario.role,
      // Fail closed: only roles known to write get write actions.
      soloLectura: usuario.role !== 'admin' && usuario.role !== 'analyst',
      escenario: ESCENARIOS.find((e) => e.id === escenarioId) ?? ESCENARIO_INICIAL,
      cambiarEscenario: (id: string) => {
        if (!ESCENARIOS.some((e) => e.id === id)) return
        setEscenarioId(id)
        try {
          localStorage.setItem(CLAVE_ESCENARIO, id)
        } catch {
          /* La selección sigue activa en esta sesión. */
        }
      },
      escenarios: ESCENARIOS,
    }
  }, [usuario, escenarioId])

  if (me.isError) {
    return (
      <Vacio
        icono={WarningCircleIcon}
        titulo="No pudimos cargar tu perfil"
        descripcion="Revisa tu conexión e inténtalo de nuevo."
        accion={
          <div className="flex gap-3">
            <Boton onClick={() => void me.refetch()}>Reintentar</Boton>
            <Boton variante="discreto" onClick={() => void signOut()}>
              Cerrar sesión
            </Boton>
          </div>
        }
      />
    )
  }
  if (!valor) return <Cargando etiqueta="Cargando tu perfil" />
  return <SesionContexto.Provider value={valor}>{children}</SesionContexto.Provider>
}

export function useSesion() {
  const valor = useContext(SesionContexto)
  if (!valor) throw new Error('useSesion necesita estar dentro de ProveedorSesion')
  return valor
}
