import { createContext, useContext } from 'react'
import { useSesion } from './sesion'
import { riesgoDemo } from '@/lib/riesgo-demo'
import type { CasoLocal, CasosLocales, EvidenciaLocal } from '@/lib/gestion'
import type { ClienteCartera, EstadoGestion } from '@/lib/api/types'
import type { BackendCarteraItem } from '@/lib/api/cauce'

export const ContextoOperaciones = createContext<{
  carteraBase: ClienteCartera[]
  backendMeta: Record<string, BackendCarteraItem>
  cargandoCartera: boolean
  casos: CasosLocales
  registrar: (
    clienteId: string,
    accion: string,
    detalle: string,
    estado: EstadoGestion,
    extras?: Partial<Pick<CasoLocal, 'alternativa' | 'proximaRevision'>>,
  ) => void
  adjuntar: (clienteId: string, archivo: File) => Promise<void>
  revisar: (clienteId: string, evidenciaId: string, resultado: EvidenciaLocal['revision']) => void
} | null>(null)

export function useOperaciones() {
  const valor = useContext(ContextoOperaciones)
  if (!valor) throw new Error('Falta ProveedorOperaciones')
  return valor
}

export function useCartera() {
  const { perfil, escenario } = useSesion()
  const { carteraBase, casos } = useOperaciones()
  return carteraBase
    .filter((c) => perfil.id === 'jefe' || c.asesor === perfil.nombre)
    .map((c) => ({
      ...riesgoDemo(c, escenario.severidad),
      estadoGestion: casos[c.clienteId]?.estado ?? c.estadoGestion,
    }))
}
