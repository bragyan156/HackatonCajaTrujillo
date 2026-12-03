import type { Escenario, Procedencia } from '@/lib/api/types'

export const ESCENARIOS: Escenario[] = [
  {
    id: 'esc-2026-fuerte',
    nombre: 'Lluvias intensas, severidad fuerte',
    severidad: 'fuerte',
    fechaCorte: '2026-12-01',
    horizonteDias: 60,
    cobertura: ['La Libertad', 'Lambayeque', 'Piura'],
    estado: 'activo',
  },
  {
    id: 'esc-2026-moderado',
    nombre: 'Lluvias estacionales, severidad moderada',
    severidad: 'moderado',
    fechaCorte: '2026-12-01',
    horizonteDias: 30,
    cobertura: ['La Libertad'],
    estado: 'archivado',
  },
  {
    id: 'esc-base',
    nombre: 'Sin evento climático',
    severidad: 'normal',
    fechaCorte: '2026-12-01',
    horizonteDias: 30,
    cobertura: ['La Libertad', 'Lambayeque', 'Piura'],
    estado: 'archivado',
  },
]

export const PROCEDENCIA: Procedencia = {
  origen: 'sintetico',
  fechaCorte: '2026-12-01',
  version: 'demo-0.1',
}
