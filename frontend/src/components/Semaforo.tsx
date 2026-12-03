import { EyeIcon, ShieldCheckIcon, WarningIcon, WarningOctagonIcon, type Icon } from '@phosphor-icons/react'
import type { NivelRiesgo } from '@/lib/api/types'

export const NIVELES: Record<NivelRiesgo, { etiqueta: string; texto: string; fondo: string; icono: Icon }> = {
  bajo: { etiqueta: 'Bajo', texto: 'text-bajo', fondo: 'bg-bajo', icono: ShieldCheckIcon },
  expuesto: { etiqueta: 'Expuesto', texto: 'text-expuesto', fondo: 'bg-expuesto', icono: EyeIcon },
  vulnerable: { etiqueta: 'Vulnerable', texto: 'text-vulnerable', fondo: 'bg-vulnerable', icono: WarningIcon },
  critico: { etiqueta: 'Crítico', texto: 'text-critico', fondo: 'bg-critico', icono: WarningOctagonIcon },
}

/** Forma, texto y color identifican el riesgo. */
export function Semaforo({ nivel, soloIcono = false }: { nivel: NivelRiesgo; soloIcono?: boolean }) {
  const n = NIVELES[nivel]
  const Icono = n.icono
  return (
    <span className={`inline-flex items-center gap-2 text-meta font-medium ${n.texto}`} title={soloIcono ? n.etiqueta : undefined}>
      <Icono size={16} weight="duotone" aria-hidden />
      <span className={soloIcono ? 'sr-only' : undefined}>{n.etiqueta}</span>
    </span>
  )
}
