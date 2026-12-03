import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { IDS, mockDb } from '@/mocks/db'
import { MOCK_UPLOAD_URL } from '@/mocks/handlers'
import { server } from '@/mocks/server'
import { renderRoute } from '@/test/render'

describe('lista de datasets', () => {
  it('muestra los datasets que devuelve la API', async () => {
    renderRoute('/datasets')
    const tabla = await screen.findByRole('table', { name: 'Datasets' })
    expect(within(tabla).getByRole('link', { name: 'Customers' })).toHaveAttribute('href', `/datasets/${IDS.dataset}`)
    expect(within(tabla).getByText('Loans')).toBeInTheDocument()
    expect(within(tabla).getByText('v1')).toBeInTheDocument()
  })
})

describe('formulario de nuevo dataset', () => {
  it('valida el nombre antes de enviar', async () => {
    let posted = false
    server.events.on('request:start', ({ request }) => {
      if (request.method === 'POST') posted = true
    })
    const user = userEvent.setup()
    renderRoute('/datasets')
    await screen.findByText('Customers')
    await user.click(screen.getByRole('button', { name: /crear dataset/i }))
    expect(await screen.findByText('El nombre es obligatorio')).toBeInTheDocument()
    expect(posted).toBe(false)
  })

  it('envía un dataset válido y lo muestra en la lista', async () => {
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
    await user.type(screen.getByLabelText('Nombre'), 'Sales')
    await user.type(screen.getByLabelText('Descripción'), 'Monthly sales')
    await user.click(screen.getByRole('button', { name: /crear dataset/i }))
    expect(await screen.findByText('Sales')).toBeInTheDocument()
    expect(body).toEqual({ name: 'Sales', description: 'Monthly sales' })
    expect(screen.getByLabelText('Nombre')).toHaveValue('')
  })

  it('muestra el error del servidor', async () => {
    server.use(
      http.post(`${env.apiUrl}/api/v1/datasets`, () =>
        HttpResponse.json({ error: { code: 'conflict', message: 'Nombre duplicado' } }, { status: 409 }),
      ),
    )
    const user = userEvent.setup()
    renderRoute('/datasets')
    await screen.findByText('Customers')
    await user.type(screen.getByLabelText('Nombre'), 'Customers')
    await user.click(screen.getByRole('button', { name: /crear dataset/i }))
    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })
})

describe('flujo de subida de CSV', () => {
  it('pide la URL firmada, hace PUT del archivo, crea la versión y la muestra', async () => {
    const calls: string[] = []
    server.events.on('request:start', ({ request }) => {
      const url = new URL(request.url)
      if (request.method !== 'GET') calls.push(`${request.method} ${url.pathname}`)
    })
    const user = userEvent.setup()
    renderRoute(`/datasets/${IDS.dataset2}`)
    await screen.findByRole('heading', { name: 'Loans' })
    expect(screen.getByRole('button', { name: 'Subir CSV' })).toBeDisabled()

    const file = new File(['a,b\n1,2\n'], 'loans.csv', { type: 'text/csv' })
    await user.upload(screen.getByLabelText('Archivo CSV'), file)
    await user.click(screen.getByRole('button', { name: /subir csv/i }))

    await waitFor(() => expect(calls).toHaveLength(3))
    expect(calls[0]).toBe(`POST /api/v1/datasets/${IDS.dataset2}/uploads`)
    expect(calls[1]).toMatch(new RegExp(`^PUT ${new URL(MOCK_UPLOAD_URL).pathname}/`))
    expect(calls[2]).toBe(`POST /api/v1/datasets/${IDS.dataset2}/versions`)

    const table = await screen.findByRole('table', { name: 'Versiones' })
    expect(await within(table).findByText('v1')).toBeInTheDocument()
  })
})

describe('detalle del dataset', () => {
  it('previsualiza una versión', async () => {
    const user = userEvent.setup()
    renderRoute(`/datasets/${IDS.dataset}`)
    const versiones = await screen.findByRole('table', { name: 'Versiones' })
    await user.click(within(versiones).getByRole('button', { name: 'Vista previa' }))
    expect(await screen.findByRole('table', { name: 'Vista previa' })).toBeInTheDocument()
  })

  it('muestra el reporte de calidad de la versión más reciente', async () => {
    mockDb.versions[0]!.quality_report = { nulls: 0 }
    const user = userEvent.setup()
    renderRoute(`/datasets/${IDS.dataset}`)
    await screen.findByRole('table', { name: 'Versiones' })
    await user.click(screen.getByRole('tab', { name: 'Calidad' }))
    expect(await screen.findByText('Reporte de calidad (v1)')).toBeInTheDocument()
    expect(screen.getByText('nulls')).toBeInTheDocument()
  })

  it('muestra las diferencias entre dos versiones', async () => {
    mockDb.versions.push({ ...mockDb.versions[0]!, id: '20000000-0000-4000-8000-000000000099', version: 2, row_count: 5 })
    const user = userEvent.setup()
    renderRoute(`/datasets/${IDS.dataset}`)
    await screen.findByRole('table', { name: 'Versiones' })
    await user.click(screen.getByRole('tab', { name: 'Diferencias' }))
    await user.selectOptions(screen.getByLabelText('Versión inicial'), 'v1')
    await user.selectOptions(screen.getByLabelText('Versión final'), 'v2')
    expect(await screen.findByText(/Cambio en filas/)).toBeInTheDocument()
  })
})
