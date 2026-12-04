import { screen, waitFor, within } from '@testing-library/react'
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
import { renderRoute } from '@/test/render'
import { image, recordWrites, useRole } from '../evidence/test-support'

const api = `${env.apiUrl}/api/v1/evidence`
const CLIENTE = 'CL-004821'

async function abrirEvidencias() {
  const user = userEvent.setup()
  renderRoute(`/cartera?cliente=${CLIENTE}&tab=gestion`)
  await user.click(await screen.findByRole('tab', { name: /^Evidencias/ }))
  return user
}

function sembrarDocumento(overrides = {}) {
  const doc = makeEvidence({
    kind: 'document',
    status: 'needs_review',
    client_code: CLIENTE,
    job_id: '70000000-0000-4000-8000-000000000001',
    extraction: MOCK_EXTRACTION,
    ...overrides,
  })
  mockDb.evidence.push(doc)
  return doc
}

afterEach(() => localStorage.clear())

describe('evidencias dentro del expediente', () => {
  it('guarda una foto: URL firmada, PUT, registro, miniatura y contador de la pestaña', async () => {
    const calls = recordWrites()
    let body: unknown
    server.use(
      http.post(`${api}/photos`, async ({ request }) => {
        body = await request.json()
        const item = makeEvidence({ client_code: CLIENTE, description: 'Fachada' })
        mockDb.evidence.unshift(item)
        return HttpResponse.json({ data: item }, { status: 201 })
      }),
    )
    const user = await abrirEvidencias()
    await user.type(await screen.findByLabelText('Descripción (opcional)'), 'Fachada')
    await user.upload(screen.getByLabelText('Imagen'), image())
    await user.click(screen.getByRole('button', { name: 'Subir foto' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Foto guardada')
    expect(calls[0]).toBe('POST /api/v1/evidence/uploads')
    expect(calls[1]).toMatch(new RegExp(`^PUT ${new URL(MOCK_EVIDENCE_UPLOAD_URL).pathname}/`))
    expect(calls[2]).toBe('POST /api/v1/evidence/photos')
    expect(body).toEqual({
      storage_path: expect.stringMatching(/^evidence\/uploads\/.+\.jpg$/),
      client_code: CLIENTE,
      description: 'Fachada',
    })
    const lista = await screen.findByRole('list', { name: 'Evidencias del cliente' })
    expect(await within(lista).findByAltText(`Imagen de la evidencia de ${CLIENTE}`)).toHaveAttribute('src', MOCK_IMAGE_URL)
    expect(within(lista).getByText('Guardada')).toBeInTheDocument()
    expect(within(lista).getByText('Fachada')).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Evidencias 1' })).toBeInTheDocument()
  })

  it('envía un documento a leer y muestra que se está leyendo', async () => {
    const calls = recordWrites()
    const user = await abrirEvidencias()
    await user.selectOptions(await screen.findByLabelText('Tipo de evidencia'), 'document')
    await user.upload(screen.getByLabelText('Imagen'), image('cuaderno.png', 'image/png'))
    await user.click(screen.getByRole('button', { name: 'Subir y leer datos' }))

    expect(await screen.findByText('Leyendo los datos de la imagen…')).toBeInTheDocument()
    expect(calls.at(-1)).toBe('POST /api/v1/evidence/documents')
  })

  it('rechaza archivos que no son imagen o pesan más de 10 MB antes de subir', async () => {
    const calls = recordWrites()
    const user = userEvent.setup({ applyAccept: false })
    renderRoute(`/cartera?cliente=${CLIENTE}&tab=gestion`)
    await user.click(await screen.findByRole('tab', { name: /^Evidencias/ }))
    const input = await screen.findByLabelText('Imagen')
    expect(input).toHaveAttribute('accept', expect.stringContaining('image/webp'))
    await user.upload(input, image('boleta.pdf', 'application/pdf'))
    expect(screen.getByText('Solo imágenes JPEG, PNG o WebP')).toBeInTheDocument()
    await user.upload(input, image('grande.jpg', 'image/jpeg', 10 * 1024 * 1024 + 1))
    expect(screen.getByText('La imagen debe pesar 10 MB o menos')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Subir foto' }))
    expect(screen.getByText('Elige una imagen')).toBeInTheDocument()
    expect(calls).toEqual([])
  })

  it('el lector no puede subir, corregir ni confirmar', async () => {
    useRole('viewer')
    sembrarDocumento()
    await abrirEvidencias()
    expect(await screen.findByText('Por revisar')).toBeInTheDocument()
    expect(screen.getByText('Venta de pan')).toBeInTheDocument()
    expect(screen.queryByLabelText('Imagen')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Confirmar datos' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Guardar correcciones' })).not.toBeInTheDocument()
  })
})

describe('revisión de datos leídos', () => {
  it('muestra la lectura pendiente hasta que los datos están listos', async () => {
    const doc = makeEvidence({ kind: 'document', status: 'queued', client_code: CLIENTE, job_id: 'j' })
    mockDb.evidence.push(doc)
    await abrirEvidencias()
    expect(await screen.findByText('Leyendo los datos de la imagen…')).toBeInTheDocument()
    expect(await screen.findByLabelText('Línea 1 monto', {}, { timeout: 8000 })).toHaveValue('120.50')
    expect(screen.queryByText('Leyendo los datos de la imagen…')).not.toBeInTheDocument()
  }, 15000)

  it('guarda las líneas corregidas y luego las confirma', async () => {
    sembrarDocumento()
    let body: unknown
    server.events.on('request:start', async ({ request }) => {
      if (request.method === 'PUT' && request.url.endsWith('/extraction')) body = await request.clone().json()
    })
    const user = await abrirEvidencias()
    expect(await screen.findByText('Una línea no se pudo leer')).toBeInTheDocument()
    const monto = await screen.findByLabelText('Línea 1 monto')
    await user.clear(monto)
    await user.type(monto, '100')
    await user.click(screen.getByRole('button', { name: 'Quitar línea 2' }))
    await user.click(screen.getByRole('button', { name: 'Guardar correcciones' }))

    await waitFor(() => expect(body).toBeDefined())
    expect(body).toEqual({
      document_type: 'sales_notebook',
      document_date: '2026-01-05',
      currency: 'PEN',
      total: '150.50',
      confidence: 'high',
      warnings: ['Una línea no se pudo leer'],
      entries: [{ description: 'Venta de pan', amount: '100', movement: 'income', entry_date: '2026-01-05', quantity: null, unit_price: null }],
    })
    await waitFor(() => expect(screen.getByLabelText('Línea 1 monto')).toHaveValue('100.00'))

    await user.click(screen.getByRole('button', { name: 'Confirmar datos' }))
    expect(await screen.findByText('Confirmada')).toBeInTheDocument()
    const lineas = await screen.findByRole('table', { name: 'Líneas' })
    expect(within(lineas).getByText(/100\.00/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Guardar correcciones' })).not.toBeInTheDocument()
    expect(mockDb.evidence.some((e) => e.status === 'confirmed' && e.client_code === CLIENTE)).toBe(true)
  })

  it('no envía un monto que no es número', async () => {
    sembrarDocumento()
    const calls = recordWrites()
    const user = await abrirEvidencias()
    const monto = await screen.findByLabelText('Línea 1 monto')
    await user.clear(monto)
    await user.type(monto, '12,5')
    await user.click(screen.getByRole('button', { name: 'Guardar correcciones' }))
    expect(await screen.findByText('Ingresa un monto como 12.50')).toBeInTheDocument()
    expect(calls).toEqual([])
  })

  it('permite digitar a mano un documento que no se pudo leer', async () => {
    sembrarDocumento({ status: 'failed', extraction: null, error: 'The file is not a readable image' })
    const user = await abrirEvidencias()
    expect(await screen.findByText(/No se pudieron leer los datos: The file is not a readable image/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Confirmar datos' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Agregar línea' }))
    await user.type(screen.getByLabelText('Línea 1 descripción'), 'Venta')
    await user.type(screen.getByLabelText('Línea 1 monto'), '80')
    await user.click(screen.getByRole('button', { name: 'Guardar correcciones' }))
    expect(await screen.findByRole('button', { name: 'Confirmar datos' })).toBeInTheDocument()
  })
})

describe('gestión local sin cambios', () => {
  it('sigue registrando una actividad', async () => {
    const user = userEvent.setup()
    renderRoute(`/cartera?cliente=${CLIENTE}&tab=gestion`)
    await user.type(await screen.findByLabelText('Observación'), 'Llamé al cliente')
    await user.click(screen.getByRole('button', { name: 'Guardar registro' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Contacto registrado')
    expect(screen.getByText('Llamé al cliente')).toBeInTheDocument()
  })
})
