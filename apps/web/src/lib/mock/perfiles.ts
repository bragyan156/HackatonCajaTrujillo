import type { Perfil, PerfilId } from '@/lib/api/types'

export let PERFILES: Record<PerfilId, Perfil> = {
  jefe: {
    id: 'jefe',
    nombre: 'Lucía Vásquez',
    cargo: 'Jefa de zona',
    ambito: 'Zona Norte · 5 agencias',
    tipo: 'interno',
  },
  asesor: {
    id: 'asesor',
    nombre: 'Diego Ramos',
    cargo: 'Asesor de negocios',
    ambito: 'Trujillo Centro · 184 clientes',
    tipo: 'interno',
  },
}

export const ORDEN_PERFILES: PerfilId[] = ['jefe', 'asesor']

/** Replaced by the API profile after sign-in (see features/portfolio/cargar.ts). */
export function establecerPerfiles(perfiles: Record<PerfilId, Perfil>) {
  PERFILES = perfiles
}
