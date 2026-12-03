import {
  Broom,
  Brain,
  CloudRain,
  Cube,
  Database,
  DownloadSimple,
  FileText,
  Lightning,
  ListChecks,
  PlugsConnected,
  SquaresFour as LayoutDashboard,
  SlidersHorizontal as Sliders,
  Users,
  Kanban as Workflow,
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
  /** Título del grupo del menú; sin grupo pertenece a los módulos principales. */
  grupo?: string
}

export const GRUPO_LABORATORIO = 'Laboratorio ML'

const LABORATORIO: Omit<ModuloNav, 'grupo' | 'perfiles'>[] = [
  { ruta: '/datasets', etiqueta: 'Datasets', icono: Database },
  { ruta: '/sources', etiqueta: 'Fuentes', icono: PlugsConnected },
  { ruta: '/extractions', etiqueta: 'Extracción', icono: DownloadSimple },
  { ruta: '/cleaning', etiqueta: 'Limpieza', icono: Broom },
  { ruta: '/training', etiqueta: 'Entrenamiento', icono: Brain },
  { ruta: '/models', etiqueta: 'Modelos', icono: Cube },
  { ruta: '/inference', etiqueta: 'Inferencia', icono: Lightning },
  { ruta: '/jobs', etiqueta: 'Trabajos', icono: ListChecks },
]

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
  { ruta: '/escenarios', etiqueta: 'Simulador', icono: Sliders, perfiles: ['jefe', 'asesor'] },
  { ruta: '/cartera', etiqueta: 'Cartera', icono: Users, perfiles: ['jefe', 'asesor'], enMovil: true },
  {
    ruta: '/gestiones',
    etiqueta: 'Gestiones',
    icono: Workflow,
    perfiles: ['jefe', 'asesor'],
    enMovil: true,
  },
  { ruta: '/reportes', etiqueta: 'Reportes e impacto', icono: FileText, perfiles: ['jefe'] },
  // Laboratorio ML: same roles as the advisor modules; writes are gated by `soloLectura` in each screen.
  ...LABORATORIO.map((m): ModuloNav => ({ ...m, perfiles: ['jefe', 'asesor'], grupo: GRUPO_LABORATORIO })),
]

export function modulosDe(perfil: PerfilId) {
  return MODULOS.filter((m) => m.perfiles.includes(perfil))
}

/** Modules split into the main list and named groups, keeping their declared order. */
export function gruposDe(perfil: PerfilId) {
  const grupos: { titulo?: string; modulos: ModuloNav[] }[] = []
  for (const modulo of modulosDe(perfil)) {
    const ultimo = grupos.at(-1)
    if (ultimo && ultimo.titulo === modulo.grupo) ultimo.modulos.push(modulo)
    else grupos.push({ ...(modulo.grupo ? { titulo: modulo.grupo } : {}), modulos: [modulo] })
  }
  return grupos
}
