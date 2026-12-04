import { renderHook, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { mockDb } from '@/mocks/db'
import {
  MOCK_EVIDENCE_UPLOAD_URL,
  MOCK_EXTRACTION,
  MOCK_IMAGE_URL,
  makeEvidence,
} from '@/mocks/evidence-handlers'
import { server } from '@/mocks/server'
import { queryWrapper, renderRoute } from '@/test/render'
import { useEvidence } from '../hooks/use-evidence'

const api = `${env.apiUrl}/api/v1/evidence`

function recordWrites(): string[] {
  const calls: string[] = []
  server.events.on('request:start', ({ request }) => {
    if (request.method !== 'GET') calls.push(`${request.method} ${new URL(request.url).pathname}`)
  })
  return calls
}

function image(name = 'foto.jpg', type = 'image/jpeg', size = 10): File {
  return new File([new Uint8Array(size)], name, { type })
}

describe('upload options', () => {
  it('stores a photo as visual evidence: signed url, PUT, register, then its page', async () => {
    const calls = recordWrites()
    let body: unknown
    server.use(
      http.post(`${api}/photos`, async ({ request }) => {
        body = await request.json()
        const item = makeEvidence({ client_code: 'C-7', description: 'Fachada' })
        mockDb.evidence.unshift(item)
        return HttpResponse.json({ data: item }, { status: 201 })
      }),
    )
    const user = userEvent.setup()
    renderRoute('/evidence')
    await user.type(
      await screen.findByLabelText('Client code', { selector: '#evidence-photo-client' }),
      'C-7',
    )
    await user.type(screen.getAllByLabelText('Description (optional)')[0] as HTMLElement, 'Fachada')
    await user.upload(screen.getAllByLabelText('Image')[0] as HTMLElement, image())
    await user.click(screen.getByRole('button', { name: 'Upload photo' }))

    expect(await screen.findByRole('heading', { name: 'Client C-7' })).toBeInTheDocument()
    expect(calls[0]).toBe('POST /api/v1/evidence/uploads')
    expect(calls[1]).toMatch(new RegExp(`^PUT ${new URL(MOCK_EVIDENCE_UPLOAD_URL).pathname}/`))
    expect(calls[2]).toBe('POST /api/v1/evidence/photos')
    expect(body).toEqual({
      storage_path: expect.stringMatching(/^evidence\/uploads\/.+\.jpg$/),
      client_code: 'C-7',
      description: 'Fachada',
    })
    expect(await screen.findByAltText('Evidence image of client C-7')).toHaveAttribute(
      'src',
      MOCK_IMAGE_URL,
    )
    expect(screen.getByText('Stored')).toBeInTheDocument()
  })

  it('sends a document image to be read and shows that it is being read', async () => {
    const calls = recordWrites()
    const user = userEvent.setup()
    renderRoute('/evidence')
    await user.click(await screen.findByRole('tab', { name: 'Document with data' }))
    const panel = screen.getByRole('tabpanel')
    await user.type(within(panel).getByLabelText('Client code'), 'C-8')
    await user.upload(within(panel).getByLabelText('Image'), image('cuaderno.png', 'image/png'))
    await user.click(within(panel).getByRole('button', { name: 'Upload and read data' }))

    expect(await screen.findByText('Reading the data in the image...')).toBeInTheDocument()
    expect(calls.at(-1)).toBe('POST /api/v1/evidence/documents')
    expect(screen.getByRole('link', { name: 'Follow the job' })).toBeInTheDocument()
  })

  it('rejects files that are not images or are over 10 MB before uploading', async () => {
    const calls = recordWrites()
    const user = userEvent.setup({ applyAccept: false })
    renderRoute('/evidence')
    const input = (await screen.findAllByLabelText('Image'))[0] as HTMLElement
    await user.upload(input, image('boleta.pdf', 'application/pdf'))
    expect(screen.getByText('Only JPEG, PNG or WebP images')).toBeInTheDocument()
    await user.upload(input, image('big.jpg', 'image/jpeg', 10 * 1024 * 1024 + 1))
    expect(screen.getByText('The image must be 10 MB or smaller')).toBeInTheDocument()
    await user.type(screen.getAllByLabelText('Client code')[0] as HTMLElement, 'C-1')
    await user.click(screen.getByRole('button', { name: 'Upload photo' }))
    expect(screen.getByText('Choose an image')).toBeInTheDocument()
    expect(calls).toEqual([])
  })

  it('requires a client code', async () => {
    const user = userEvent.setup()
    renderRoute('/evidence')
    await user.upload((await screen.findAllByLabelText('Image'))[0] as HTMLElement, image())
    await user.click(screen.getByRole('button', { name: 'Upload photo' }))
    expect(await screen.findByText('Client code is required')).toBeInTheDocument()
  })

  it('hides the upload options from viewers', async () => {
    server.use(
      http.get(`${env.apiUrl}/api/v1/me`, () =>
        HttpResponse.json({ data: { id: 'u', email: 'v@example.com', role: 'viewer' } }),
      ),
    )
    mockDb.evidence.push(makeEvidence({ client_code: 'C-3' }))
    renderRoute('/evidence')
    expect(await screen.findByRole('link', { name: 'C-3' })).toBeInTheDocument()
    expect(screen.queryByRole('tab', { name: 'Visual evidence' })).not.toBeInTheDocument()
  })
})

describe('evidence list', () => {
  it('filters by client code and type', async () => {
    mockDb.evidence.push(
      makeEvidence({ client_code: 'A-1' }),
      makeEvidence({ client_code: 'B-2', kind: 'document', status: 'needs_review' }),
    )
    const user = userEvent.setup()
    renderRoute('/evidence')
    const table = () => screen.getByRole('table', { name: 'Evidence' })
    await screen.findByRole('table', { name: 'Evidence' })
    expect(within(table()).getByText('A-1')).toBeInTheDocument()
    expect(within(table()).getByText('Needs review')).toBeInTheDocument()
    const clientFilter = screen.getByLabelText('Client code', {
      selector: '#evidence-filter-client',
    })
    await user.type(clientFilter, 'B-2')
    await waitFor(() => expect(within(table()).getByText('B-2')).toBeInTheDocument())
    expect(within(table()).queryByText('A-1')).not.toBeInTheDocument()
    await user.clear(clientFilter)
    await user.selectOptions(screen.getByLabelText('Type'), 'photo')
    await waitFor(() => expect(within(table()).queryByText('B-2')).not.toBeInTheDocument())
    expect(within(table()).getByText('A-1')).toBeInTheDocument()
  })
})

describe('review of extracted data', () => {
  function seedReview(overrides = {}) {
    const doc = makeEvidence({
      kind: 'document',
      status: 'needs_review',
      client_code: 'C-5',
      job_id: '70000000-0000-4000-8000-000000000001',
      extraction: MOCK_EXTRACTION,
      ...overrides,
    })
    mockDb.evidence.push(doc)
    return doc
  }

  it('saves the corrected lines, then confirms them', async () => {
    const doc = seedReview()
    let body: unknown
    server.events.on('request:start', async ({ request }) => {
      if (request.method === 'PUT') body = await request.clone().json()
    })
    const user = userEvent.setup()
    renderRoute(`/evidence/${doc.id}`)
    expect(await screen.findByText('Una línea no se pudo leer')).toBeInTheDocument()
    const amount = screen.getByLabelText('Line 1 amount')
    expect(amount).toHaveValue('120.50')
    await user.clear(amount)
    await user.type(amount, '100')
    await user.click(screen.getByRole('button', { name: 'Remove line 2' }))
    await user.click(screen.getByRole('button', { name: 'Save corrections' }))

    await waitFor(() => expect(body).toBeDefined())
    expect(body).toEqual({
      document_type: 'sales_notebook',
      document_date: '2026-01-05',
      currency: 'PEN',
      total: '150.50',
      confidence: 'high',
      warnings: ['Una línea no se pudo leer'],
      entries: [
        {
          description: 'Venta de pan',
          amount: '100',
          movement: 'income',
          entry_date: '2026-01-05',
          quantity: null,
          unit_price: null,
        },
      ],
    })
    await waitFor(() => expect(screen.getByLabelText('Line 1 amount')).toHaveValue('100.00'))

    await user.click(screen.getByRole('button', { name: 'Confirm data' }))
    expect(await screen.findByText('Confirmed')).toBeInTheDocument()
    const lines = await screen.findByRole('table', { name: 'Lines' })
    expect(within(lines).getByText(/100\.00/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save corrections' })).not.toBeInTheDocument()
  })

  it('does not send an amount that is not a number', async () => {
    const doc = seedReview()
    const calls = recordWrites()
    const user = userEvent.setup()
    renderRoute(`/evidence/${doc.id}`)
    const amount = await screen.findByLabelText('Line 1 amount')
    await user.clear(amount)
    await user.type(amount, '12,5')
    await user.click(screen.getByRole('button', { name: 'Save corrections' }))
    expect(await screen.findByText('Enter an amount such as 12.50')).toBeInTheDocument()
    expect(calls).toEqual([])
  })

  it('lets the advisor type in a document the extractor could not read', async () => {
    const doc = seedReview({
      status: 'failed',
      extraction: null,
      error: 'The file is not a readable image',
    })
    const user = userEvent.setup()
    renderRoute(`/evidence/${doc.id}`)
    expect(
      await screen.findByText(/The data could not be read: The file is not a readable image/),
    ).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Confirm data' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Add line' }))
    await user.type(screen.getByLabelText('Line 1 description'), 'Venta')
    await user.type(screen.getByLabelText('Line 1 amount'), '80')
    await user.click(screen.getByRole('button', { name: 'Save corrections' }))
    expect(await screen.findByRole('button', { name: 'Confirm data' })).toBeInTheDocument()
  })
})

describe('useEvidence', () => {
  it('polls a queued document until its data is ready for review', async () => {
    const doc = makeEvidence({ kind: 'document', status: 'queued', job_id: 'j' })
    mockDb.evidence.push(doc)
    const { result } = renderHook(() => useEvidence(doc.id, { intervalMs: 20 }), {
      wrapper: queryWrapper(),
    })
    await waitFor(() => expect(result.current.data?.status).toBe('needs_review'))
    expect(result.current.data?.extraction?.entries).toHaveLength(2)
  })
})

describe('manager summary', () => {
  it('shows the figures of confirmed documents, a per-day chart and its table', async () => {
    mockDb.evidence.push(
      makeEvidence({
        kind: 'document',
        status: 'confirmed',
        client_code: 'C-1',
        extraction: MOCK_EXTRACTION,
      }),
      makeEvidence({
        kind: 'document',
        status: 'needs_review',
        client_code: 'C-1',
        extraction: MOCK_EXTRACTION,
      }),
      makeEvidence({ client_code: 'C-2' }),
    )
    const user = userEvent.setup()
    renderRoute('/evidence/summary')
    const figures = await screen.findByRole('region', { name: 'Key figures' })
    expect(within(figures).getByText(/120\.50/)).toBeInTheDocument()
    expect(within(figures).getByText(/45\.00/)).toBeInTheDocument()
    expect(within(figures).getByText(/75\.50/)).toBeInTheDocument()
    expect(within(figures).getByText('1 pending review · 1 photos')).toBeInTheDocument()

    const days = screen.getAllByRole('img', { name: /^2026-01-0\d: income/ })
    expect(days).toHaveLength(2)
    await user.hover(days[0] as HTMLElement)
    expect(await screen.findByRole('tooltip')).toHaveTextContent('2026-01-05')

    const perDay = screen.getByRole('table', { name: 'Amounts per day', hidden: true })
    expect(within(perDay).getAllByRole('row', { hidden: true })).toHaveLength(3)
    const perType = screen.getByRole('table', { name: 'Amounts by document type' })
    expect(within(perType).getByText('Sales notebook')).toBeInTheDocument()

    await user.type(screen.getByLabelText('Client code (empty for all clients)'), 'C-2')
    await waitFor(() => expect(screen.getByText('No confirmed documents yet.')).toBeInTheDocument())
  })
})
