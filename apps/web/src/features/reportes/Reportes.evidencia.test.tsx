import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { mockDb } from '@/mocks/db'
import { MOCK_EXTRACTION, makeEvidence } from '@/mocks/evidence-handlers'
import { renderRoute } from '@/test/render'
import { useRole } from '../evidence/test-support'

describe('resumen de evidencia de la zona', () => {
  it('el jefe ve ingresos, gastos, importes por día y por tipo de documento', async () => {
    useRole('admin')
    mockDb.evidence.push(
      makeEvidence({ kind: 'document', status: 'confirmed', client_code: 'CL-1', extraction: MOCK_EXTRACTION }),
      makeEvidence({ kind: 'document', status: 'needs_review', client_code: 'CL-1', extraction: MOCK_EXTRACTION }),
    )
    renderRoute('/reportes')
    await userEvent.click(await screen.findByRole('tab', { name: 'Evidencias' }))
    const resumen = await screen.findByRole('region', { name: 'Evidencia de la zona' })
    expect((await within(resumen).findByText('Ingresos confirmados')).parentElement).toHaveTextContent(/120\.50/)
    expect(within(resumen).getByText('Gastos confirmados').parentElement).toHaveTextContent(/45\.00/)
    expect(within(resumen).getByText('Neto').parentElement).toHaveTextContent(/75\.50/)
    expect(within(resumen).getByText('Documentos confirmados').parentElement).toHaveTextContent('1')
    expect(within(resumen).getByText('Pendientes de revisión').parentElement).toHaveTextContent('1')
    await userEvent.click(within(resumen).getByText('Ver desglose de documentos'))
    const dias = within(resumen).getByRole('table', { name: 'Importes por día' })
    expect(within(dias).getAllByRole('row')).toHaveLength(3)
    const tipos = within(resumen).getByRole('table', { name: 'Importes por tipo de documento' })
    expect(within(tipos).getByText('Cuaderno de ventas')).toBeInTheDocument()
  })

  it('el asesor no ve el resumen de la zona', async () => {
    renderRoute('/reportes')
    expect(await screen.findByRole('heading', { name: 'Tu trabajo de hoy' })).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Evidencia de la zona' })).not.toBeInTheDocument()
  })
})
