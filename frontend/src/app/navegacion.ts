import {
  CloudRain,
  FileText,
  SquaresFour as LayoutDashboard,
  Users,
  type Icon,
} from '@phosphor-icons/react'
import type { PerfilId } from '@/lib/api/types'

export interface ModuloNav {
  ruta: string
  etiqueta: string
  icono: Icon
  perfiles: PerfilId[]
  /** Aparece en la barra inferior del celular. */
  enMovil?: boolean
}

/** Módulos internos. El mapa territorial forma parte del monitor. */
export const MODULOS: ModuloNav[] = [
  {
    ruta: '/dashboard',
    etiqueta: 'Resumen',
    icono: LayoutDashboard,
    perfiles: ['jefe', 'asesor'],
    enMovil: true,
  },
  { ruta: '/clima', etiqueta: 'Monitor de riesgos', icono: CloudRain, perfiles: ['jefe', 'asesor'], enMovil: true },
  { ruta: '/cartera', etiqueta: 'Cartera', icono: Users, perfiles: ['jefe', 'asesor'], enMovil: true },
  { ruta: '/reportes', etiqueta: 'Reportes e impacto', icono: FileText, perfiles: ['jefe'] },
]

export function modulosDe(perfil: PerfilId) {
  return MODULOS.filter((m) => m.perfiles.includes(perfil))
}
