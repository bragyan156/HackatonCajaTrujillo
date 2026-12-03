import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useRole } from '@/features/evidence/test-support'
import { mockDb } from '@/mocks/db'
import { MOCK_EXTRACTION, makeEvidence } from '@/mocks/evidence-handlers'
import { renderRoute } from '@/test/render'

describe('evidencias por revisar del asesor', () => {
  it('cuenta los documentos reales por revisar de su propia cartera y lleva a revisarlos', async () => {
    useRole('analyst')
    mockDb.evidence.push(
      // Diego Ramos (demo advisor) owns CL-004821, CL-009012 and CL-006558.
      makeEvidence({ kind: 'document', status: 'needs_review', client_code: 'CL-004821', extraction: MOCK_EXTRACTION }),
      makeEvidence({ kind: 'document', status: 'failed', client_code: 'CL-009012', error: 'ilegible' }),
      makeEvidence({ kind: 'document', status: 'confirmed', client_code: 'CL-006558', extraction: MOCK_EXTRACTION }),
      makeEvidence({ kind: 'photo', status: 'stored', client_code: 'CL-006558' }),
      // Another advisor's client does not count.
      makeEvidence({ kind: 'document', status: 'needs_review', client_code: 'CL-007340', extraction: MOCK_EXTRACTION }),
    )
    const user = userEvent.setup()
    renderRoute('/dashboard')

    expect(await screen.findByText('2 documentos por revisar')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Revisar' }))
    expect(await screen.findByRole('tab', { name: /Evidencias/, selected: true })).toBeInTheDocument()
  })

  it('sin documentos por revisar no muestra el aviso', async () => {
    useRole('analyst')
    renderRoute('/dashboard')
    expect(await screen.findByRole('heading', { name: 'Tu trabajo de hoy' })).toBeInTheDocument()
    expect(screen.queryByText(/documentos? por revisar/)).not.toBeInTheDocument()
  })
})
