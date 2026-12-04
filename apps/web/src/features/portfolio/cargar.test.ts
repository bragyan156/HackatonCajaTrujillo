import { makePortfolioMonitor } from '@/mocks/portfolio-handlers'
import { escenarioDe } from './cargar'
import type { Workspace } from './types'

const agencia = (agencia_id: string, departamento: string) =>
  ({ agencia_id, departamento }) as Workspace['agencies'][number]

describe('escenarioDe', () => {
  it('describe la corrida del modelo que viene de la base', () => {
    const workspace = {
      data_until: '2025-12',
      generated_at: '2026-12-04T07:06:00+00:00',
      zone_name: 'Zona Norte',
      agencies: [
        agencia('AG-1301', 'LA LIBERTAD'),
        agencia('AG-1401', 'LAMBAYEQUE'),
        agencia('AG-1302', 'LA LIBERTAD'),
      ],
    } as Workspace
    expect(escenarioDe(workspace, makePortfolioMonitor(3))).toEqual({
      id: 'modelo-2025-12',
      nombre: 'Pronóstico de lluvias del modelo, datos a diciembre 2025',
      severidad: 'fuerte',
      fechaCorte: '2025-12-31',
      horizonteDias: 90,
      cobertura: ['La Libertad', 'Lambayeque'],
      estado: 'activo',
    })
  })
})
