import type { Perfil, PerfilId } from '@/lib/api/types'

export const PERFILES: Record<PerfilId, Perfil> = {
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
