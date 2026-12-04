import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import type { Escenario, Perfil, PerfilId } from '@/lib/api/types'
import { PERFILES } from '@/lib/mock/perfiles'
import { ESCENARIOS } from '@/lib/mock/escenarios'
import { supabase } from '@/lib/supabase'

export interface AuthUsuario {
  id: string
  email: string
}

interface SesionValor {
  user: AuthUsuario | null
  cargandoAuth: boolean
  signIn: (email: string, password: string) => Promise<void>
  signOut: () => Promise<void>
  perfil: Perfil
  cambiarPerfil: (id: PerfilId) => void
  escenario: Escenario
  cambiarEscenario: (id: string) => void
  escenarios: Escenario[]
}

const SesionContexto = createContext<SesionValor | null>(null)

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUsuario | null>(null)
  const [cargandoAuth, setCargandoAuth] = useState(true)
  const [perfilId, setPerfilId] = useState<PerfilId>('jefe')
  const [escenarioId, setEscenarioId] = useState(() => {
    try {
      const id = localStorage.getItem('cauce.escenario.v1')
      return ESCENARIOS.some((e) => e.id === id) ? id! : ESCENARIOS[0].id
    } catch {
      return ESCENARIOS[0].id
    }
  })

  useEffect(() => {
    let active = true
    supabase.auth
      .getSession()
      .then(({ data }) => {
        if (!active) return
        const u = data.session?.user
        setUser(u ? { id: u.id, email: u.email ?? '' } : null)
      })
      .finally(() => {
        if (active) setCargandoAuth(false)
      })

    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      const u = session?.user
      setUser(u ? { id: u.id, email: u.email ?? '' } : null)
      setCargandoAuth(false)
    })

    return () => {
      active = false
      sub.subscription.unsubscribe()
    }
  }, [])

  async function signIn(email: string, password: string) {
    const { error } = await supabase.auth.signInWithPassword({ email, password })
    if (error) throw new Error(error.message)
  }

  async function signOut() {
    await supabase.auth.signOut()
  }

  const valor = useMemo<SesionValor>(
    () => ({
      user,
      cargandoAuth,
      signIn,
      signOut,
      perfil: PERFILES[perfilId],
      cambiarPerfil: setPerfilId,
      escenario: ESCENARIOS.find((e) => e.id === escenarioId) ?? ESCENARIOS[0],
      cambiarEscenario: (id: string) => {
        if (!ESCENARIOS.some((e) => e.id === id)) return
        setEscenarioId(id)
        try {
          localStorage.setItem('cauce.escenario.v1', id)
        } catch {
          /* La selección sigue activa en esta sesión. */
        }
      },
      escenarios: ESCENARIOS,
    }),
    [user, cargandoAuth, perfilId, escenarioId],
  )

  return <SesionContexto.Provider value={valor}>{children}</SesionContexto.Provider>
}

export function useSesion() {
  const valor = useContext(SesionContexto)
  if (!valor) throw new Error('Falta ProveedorSesion')
  return valor
}
