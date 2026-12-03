import { createContext, useContext } from 'react'
import { CARTERA } from '@/lib/mock/cartera'
import { useSesion } from './sesion'
import { riesgoDemo } from '@/lib/riesgo-demo'
import { casoDe, type CasoLocal, type CasosLocales, type EvidenciaLocal } from '@/lib/gestion'
import type { EstadoGestion } from '@/lib/api/types'

export const ContextoOperaciones = createContext<{
  casos: CasosLocales
  registrar: (clienteId: string, accion: string, detalle: string, estado: EstadoGestion, extras?: Partial<Pick<CasoLocal, 'alternativa' | 'proximaRevision'>>) => void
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
  const { casos } = useOperaciones()
  return CARTERA
    .filter((c) => perfil.id === 'jefe' || c.asesor === perfil.nombre)
    .map((c) => ({ ...riesgoDemo(c, escenario.severidad), estadoGestion: casoDe(casos, c.clienteId).estado }))
}
