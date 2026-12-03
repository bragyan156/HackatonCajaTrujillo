import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'
import type { Escenario, Perfil, PerfilId } from '@/lib/api/types'
import { PERFILES } from '@/lib/mock/perfiles'
import { ESCENARIOS } from '@/lib/mock/escenarios'

interface SesionValor {
  perfil: Perfil
  cambiarPerfil: (id: PerfilId) => void
  escenario: Escenario
  cambiarEscenario: (id: string) => void
  escenarios: Escenario[]
}

const SesionContexto = createContext<SesionValor | null>(null)

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [perfilId, setPerfilId] = useState<PerfilId>('jefe')
  const [escenarioId, setEscenarioId] = useState(() => {
    try {
      const id = localStorage.getItem('cauce.escenario.v1')
      return ESCENARIOS.some((e) => e.id === id) ? id! : ESCENARIOS[0].id
    } catch { return ESCENARIOS[0].id }
  })

  const valor = useMemo<SesionValor>(
    () => ({
      perfil: PERFILES[perfilId],
      cambiarPerfil: setPerfilId,
      escenario: ESCENARIOS.find((e) => e.id === escenarioId) ?? ESCENARIOS[0],
      cambiarEscenario: (id: string) => {
        if (!ESCENARIOS.some((e) => e.id === id)) return
        setEscenarioId(id)
        try { localStorage.setItem('cauce.escenario.v1', id) } catch { /* La selección sigue activa en esta sesión. */ }
      },
      escenarios: ESCENARIOS,
    }),
    [perfilId, escenarioId],
  )

  return <SesionContexto.Provider value={valor}>{children}</SesionContexto.Provider>
}

export function useSesion() {
  const valor = useContext(SesionContexto)
  if (!valor) throw new Error('useSesion necesita estar dentro de ProveedorSesion')
  return valor
}
