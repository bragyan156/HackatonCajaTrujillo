import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { IDS, mockDb } from '@/mocks/db'
import { MOCK_UPLOAD_URL } from '@/mocks/handlers'
import { server } from '@/mocks/server'
import { renderRoute } from '@/test/render'

describe('dataset list', () => {
  it('renders the datasets returned by the API', async () => {
    renderRoute('/datasets')
    expect(await screen.findByText('Customers')).toBeInTheDocument()
    expect(screen.getByText('Loans')).toBeInTheDocument()
  })
})

describe('create dataset form', () => {
  it('validates the name before posting', async () => {
    let posted = false
    server.events.on('request:start', ({ request }) => {
      if (request.method === 'POST') posted = true
    })
    const user = userEvent.setup()
    renderRoute('/datasets')
    await screen.findByText('Customers')
    await user.click(screen.getByRole('button', { name: /create dataset/i }))
    expect(await screen.findByText('Name is required')).toBeInTheDocument()
    expect(posted).toBe(false)
  })

  it('posts a valid dataset and shows it in the list', async () => {
    let body: unknown
    server.use(
      http.post(`${env.apiUrl}/api/v1/datasets`, async ({ request }) => {
        body = await request.json()
        mockDb.datasets.push({
          id: IDS.dataset2.replace(/2$/, '9'),
          name: 'Sales',
          description: 'Monthly sales',
          created_by: null,
          latest_version: null,
          created_at: '2026-12-03T10:00:00Z',
          updated_at: '2026-12-03T10:00:00Z',
        })
        return HttpResponse.json({ data: mockDb.datasets.at(-1) }, { status: 201 })
      }),
    )
    const user = userEvent.setup()
    renderRoute('/datasets')
    await screen.findByText('Customers')
    await user.type(screen.getByLabelText('Name'), 'Sales')
    await user.type(screen.getByLabelText('Description'), 'Monthly sales')
    await user.click(screen.getByRole('button', { name: /create dataset/i }))
    expect(await screen.findByText('Sales')).toBeInTheDocument()
    expect(body).toEqual({ name: 'Sales', description: 'Monthly sales' })
  })
})

describe('CSV upload flow', () => {
  it('requests a signed url, PUTs the file, creates the version and shows it', async () => {
    const calls: string[] = []
    server.events.on('request:start', ({ request }) => {
      const url = new URL(request.url)
      if (request.method !== 'GET') calls.push(`${request.method} ${url.pathname}`)
    })
    const user = userEvent.setup()
    renderRoute(`/datasets/${IDS.dataset2}`)
    await screen.findByRole('heading', { name: 'Loans' })

    const file = new File(['a,b\n1,2\n'], 'loans.csv', { type: 'text/csv' })
    await user.upload(screen.getByLabelText('CSV file'), file)
    await user.click(screen.getByRole('button', { name: /upload csv/i }))

    await waitFor(() => expect(calls).toHaveLength(3))
    expect(calls[0]).toBe(`POST /api/v1/datasets/${IDS.dataset2}/uploads`)
    expect(calls[1]).toMatch(new RegExp(`^PUT ${new URL(MOCK_UPLOAD_URL).pathname}/`))
    expect(calls[2]).toBe(`POST /api/v1/datasets/${IDS.dataset2}/versions`)

    const table = await screen.findByRole('table', { name: 'Versions' })
    expect(await within(table).findByText('v1')).toBeInTheDocument()
  })
})
