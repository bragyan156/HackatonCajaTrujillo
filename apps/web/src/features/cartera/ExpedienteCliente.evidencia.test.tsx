import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { mockDb } from '@/mocks/db'
import { MOCK_EXTRACTION, makeEvidence } from '@/mocks/evidence-handlers'
import { renderRoute } from '@/test/render'

const CLIENTE = 'CL-004821'

describe('evidencia confirmada en el expediente', () => {
  it('separa las cifras confirmadas de las estimaciones y enlaza a la gestión', async () => {
    mockDb.evidence.push(
      makeEvidence({ kind: 'document', status: 'confirmed', client_code: CLIENTE, extraction: MOCK_EXTRACTION }),
      makeEvidence({ kind: 'document', status: 'needs_review', client_code: CLIENTE, extraction: MOCK_EXTRACTION }),
      makeEvidence({ kind: 'document', status: 'confirmed', client_code: 'CL-007340', extraction: MOCK_EXTRACTION }),
    )
    const user = userEvent.setup()
    renderRoute(`/cartera/${CLIENTE}`)
    await user.click(await screen.findByRole('tab', { name: 'Economía' }))
    expect(screen.getByText('Capacidad de pago estimada')).toBeInTheDocument()
    expect(screen.getByText('Ingresos mensuales estimados')).toBeInTheDocument()

    const real = await screen.findByRole('region', { name: 'Evidencia confirmada' })
    expect(within(real).getByText(/120\.50/)).toBeInTheDocument()
    expect(within(real).getByText(/45\.00/)).toBeInTheDocument()
    expect(within(real).getByText(/75\.50/)).toBeInTheDocument()
    expect(within(real).getByText('Documentos confirmados')).toBeInTheDocument()
    expect(within(real).getByText('Pendientes de revisión')).toBeInTheDocument()
    expect(within(real).getByRole('link', { name: /Ver evidencias en Gestiones/ })).toHaveAttribute('href', `/gestiones?cliente=${CLIENTE}&tab=evidencias`)
  })
})
