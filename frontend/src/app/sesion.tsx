import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'
import type { Escenario, Perfil, PerfilId } from '@/lib/api/types'
import { PERFILES } from '@/lib/mock/perfiles'
import { ESCENARIOS } from '@/lib/mock/escenarios'

interface SesionValor {
  perfil: Perfil
  cambiarPerfil: (id: PerfilId) => void
  escenario: Escenario
}

const SesionContexto = createContext<SesionValor | null>(null)

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [perfilId, setPerfilId] = useState<PerfilId>('jefe')

  const valor = useMemo<SesionValor>(
    () => ({
      perfil: PERFILES[perfilId],
      cambiarPerfil: setPerfilId,
      escenario: ESCENARIOS[0],
    }),
    [perfilId],
  )

  return <SesionContexto.Provider value={valor}>{children}</SesionContexto.Provider>
}

export function useSesion() {
  const valor = useContext(SesionContexto)
  if (!valor) throw new Error('useSesion necesita estar dentro de ProveedorSesion')
  return valor
}
