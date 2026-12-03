import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { IDS, mockDb } from '@/mocks/db'
import { enqueueJob } from '@/mocks/handlers'
import { server } from '@/mocks/server'
import { renderRoute } from '@/test/render'

function captureBodies(method: string, pathEnd: string) {
  const bodies: unknown[] = []
  server.events.on('request:start', async ({ request }) => {
    if (request.method === method && new URL(request.url).pathname.endsWith(pathEnd)) {
      bodies.push(await request.clone().json())
    }
  })
  return bodies
}

describe('fuentes', () => {
  it('lista las fuentes y crea una con config y credenciales', async () => {
    const bodies = captureBodies('POST', '/sources')
    const user = userEvent.setup()
    renderRoute('/sources')
    const tabla = await screen.findByRole('table', { name: 'Fuentes' })
    expect(within(tabla).getByText('Public CSV')).toBeInTheDocument()
    expect(within(tabla).getByText('Ninguna')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Agregar fuente' }))
    expect(await screen.findByText('El nombre es obligatorio')).toBeInTheDocument()
    expect(bodies).toHaveLength(0)

    await user.type(screen.getByLabelText('Nombre'), 'API clima')
    await user.selectOptions(screen.getByLabelText('Tipo'), 'api')
    await user.clear(screen.getByLabelText('Configuración (JSON)'))
    await user.type(screen.getByLabelText('Configuración (JSON)'), '{{"url":"x"}')
    await user.type(
      screen.getByLabelText('Credenciales (JSON, opcional, se guardan cifradas)'),
      '{{"token":"t"}',
    )
    await user.click(screen.getByRole('button', { name: 'Agregar fuente' }))
    expect(await screen.findByText('API clima')).toBeInTheDocument()
    expect(bodies).toEqual([
      { name: 'API clima', type: 'api', config: { url: 'x' }, credentials: { token: 't' } },
    ])
    expect(within(screen.getByRole('table', { name: 'Fuentes' })).getByText('Guardadas')).toBeInTheDocument()
  })

  it('rechaza una configuración que no es un objeto JSON', async () => {
    const user = userEvent.setup()
    renderRoute('/sources')
    await screen.findByRole('table', { name: 'Fuentes' })
    await user.type(screen.getByLabelText('Nombre'), 'Mala')
    await user.clear(screen.getByLabelText('Configuración (JSON)'))
    await user.type(screen.getByLabelText('Configuración (JSON)'), '[1]')
    await user.click(screen.getByRole('button', { name: 'Agregar fuente' }))
    expect(await screen.findByText('Ingresa un objeto JSON válido')).toBeInTheDocument()
  })
})

describe('extracción', () => {
  it('valida la selección, encola el trabajo y enlaza a su detalle', async () => {
    const bodies = captureBodies('POST', '/extractions')
    const user = userEvent.setup()
    renderRoute('/extractions')
    await screen.findByRole('option', { name: 'Public CSV' })
    await user.click(screen.getByRole('button', { name: 'Iniciar extracción' }))
    expect(await screen.findByText('Selecciona una fuente')).toBeInTheDocument()
    expect(screen.getByText('Selecciona un dataset')).toBeInTheDocument()
    expect(bodies).toHaveLength(0)

    await user.selectOptions(screen.getByLabelText('Fuente'), 'Public CSV')
    await user.selectOptions(screen.getByLabelText('Dataset destino'), 'Loans')
    await user.click(screen.getByRole('button', { name: 'Iniciar extracción' }))
    const enlace = await screen.findByRole('link', { name: /^Seguir tarea / })
    expect(enlace).toHaveAttribute('href', expect.stringMatching(/^\/jobs\/.+/))
    expect(bodies).toEqual([{ source_id: IDS.source, dataset_id: IDS.dataset2 }])
  })

  it('muestra las ejecuciones previas', async () => {
    mockDb.extractions.push({
      id: 'abcdef12-0000-4000-8000-000000000001',
      source_id: IDS.source,
      dataset_id: IDS.dataset,
      dataset_version_id: null,
      job_id: 'jjjjjjjj-0000-4000-8000-000000000001',
      status: 'succeeded',
      row_count: 42,
      error: null,
      created_at: '2026-12-03T10:00:00Z',
      updated_at: '2026-12-03T10:00:00Z',
    } as never)
    renderRoute('/extractions')
    const tabla = await screen.findByRole('table', { name: 'Ejecuciones de extracción' })
    expect(within(tabla).getByText('abcdef12')).toBeInTheDocument()
    expect(within(tabla).getByText('Completado')).toBeInTheDocument()
    expect(within(tabla).getByText('42')).toBeInTheDocument()
    expect(within(tabla).getByRole('link', { name: 'Ver tarea' })).toHaveAttribute(
      'href',
      '/jobs/jjjjjjjj-0000-4000-8000-000000000001',
    )
  })
})

describe('limpieza', () => {
  it('arma un pipeline ordenado, lo guarda y lo ejecuta sobre una versión', async () => {
    const pipelines = captureBodies('POST', '/cleaning/pipelines')
    const runs = captureBodies('POST', '/cleaning/runs')
    const user = userEvent.setup()
    renderRoute('/cleaning')
    await screen.findAllByRole('option', { name: 'Customers' })
    expect(screen.getByText('Aún no hay pasos.')).toBeInTheDocument()

    await user.selectOptions(screen.getByLabelText('Tipo de paso'), 'dedupe')
    await user.click(screen.getByRole('button', { name: 'Agregar paso' }))
    await user.selectOptions(screen.getByLabelText('Tipo de paso'), 'null_strategy')
    await user.click(screen.getByRole('button', { name: 'Agregar paso' }))
    const pasos = within(screen.getByRole('list', { name: 'Pasos del pipeline' }))
    expect(pasos.getAllByRole('listitem').map((li) => li.textContent)).toEqual([
      expect.stringContaining('dedupe'),
      expect.stringContaining('null_strategy'),
    ])
    expect(pasos.getByRole('button', { name: 'Subir paso 1' })).toBeDisabled()

    await user.click(pasos.getByRole('button', { name: 'Bajar paso 1' }))
    expect(pasos.getAllByRole('listitem')[0]).toHaveTextContent('null_strategy')
    await user.click(pasos.getByRole('button', { name: 'Quitar paso 1' }))
    expect(pasos.getAllByRole('listitem')).toHaveLength(1)

    await user.click(screen.getByRole('button', { name: 'Guardar pipeline' }))
    expect(await screen.findByText('El nombre del pipeline es obligatorio')).toBeInTheDocument()
    await user.type(screen.getByLabelText('Nombre del pipeline'), 'Limpieza base')
    await user.selectOptions(screen.getByLabelText('Dataset del pipeline'), 'Customers')
    await user.click(screen.getByRole('button', { name: 'Guardar pipeline' }))
    await waitFor(() => expect(pipelines).toHaveLength(1))
    expect(pipelines[0]).toEqual({
      name: 'Limpieza base',
      dataset_id: IDS.dataset,
      steps: [{ type: 'dedupe', params: {} }],
    })

    await screen.findByRole('option', { name: 'Limpieza base (1 paso)' })
    expect(screen.getByRole('button', { name: 'Ejecutar pipeline' })).toBeDisabled()
    await user.selectOptions(screen.getByLabelText('Pipeline'), 'Limpieza base (1 paso)')
    await user.selectOptions(screen.getByLabelText('Dataset'), 'Customers')
    await user.selectOptions(await screen.findByLabelText('Versión'), 'v1')
    await user.click(screen.getByRole('button', { name: 'Ejecutar pipeline' }))
    expect(await screen.findByRole('link', { name: /^Seguir tarea / })).toBeInTheDocument()
    expect(runs).toEqual([{ pipeline_id: expect.any(String), dataset_version_id: mockDb.versions[0]!.id }])
  })
})

describe('entrenamiento', () => {
  it('exige la columna objetivo y encola el entrenamiento', async () => {
    const bodies = captureBodies('POST', '/training/jobs')
    const user = userEvent.setup()
    renderRoute('/training')
    await screen.findByRole('option', { name: 'Customers' })
    expect(screen.getByRole('button', { name: 'Iniciar entrenamiento' })).toBeDisabled()
    await user.selectOptions(screen.getByLabelText('Dataset'), 'Customers')
    await user.selectOptions(await screen.findByLabelText('Versión'), 'v1')
    await user.click(screen.getByRole('button', { name: 'Iniciar entrenamiento' }))
    expect(await screen.findByText('La columna objetivo es obligatoria')).toBeInTheDocument()

    await user.type(screen.getByLabelText('Columna objetivo'), 'churn')
    await user.click(screen.getByRole('button', { name: 'Iniciar entrenamiento' }))
    expect(await screen.findByRole('link', { name: /^Seguir tarea / })).toBeInTheDocument()
    expect(bodies).toEqual([
      {
        dataset_version_id: mockDb.versions[0]!.id,
        target_column: 'churn',
        algorithm: 'random_forest',
        hyperparameters: {},
      },
    ])
  })
})

describe('registro de modelos', () => {
  it('promueve y archiva versiones', async () => {
    const user = userEvent.setup()
    renderRoute('/models')
    expect(await screen.findByText('churn')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Promover churn v1' }))
    await waitFor(() => expect(mockDb.models[0]!.versions[0]!.stage).toBe('production'))
    expect(await screen.findByText('production')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Promover churn v1' })).toBeDisabled()
    await user.click(screen.getByRole('button', { name: 'Archivar churn v1' }))
    await waitFor(() => expect(mockDb.models[0]!.versions[0]!.stage).toBe('archived'))
    expect(await screen.findByText('archived')).toBeInTheDocument()
  })

  it('muestra el error del servidor al cambiar de etapa', async () => {
    server.use(
      http.post(`${env.apiUrl}/api/v1/models/:modelId/versions/:version/:action`, () =>
        HttpResponse.json({ error: { code: 'conflict', message: 'No se puede' } }, { status: 409 }),
      ),
    )
    const user = userEvent.setup()
    renderRoute('/models')
    await user.click(await screen.findByRole('button', { name: 'Promover churn v1' }))
    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })
})

describe('inferencia', () => {
  it('envía filas JSON y muestra las predicciones', async () => {
    const bodies = captureBodies('POST', '/inference/predict')
    const user = userEvent.setup()
    renderRoute('/inference')
    await screen.findByRole('option', { name: 'churn' })
    await user.click(screen.getByRole('button', { name: 'Predecir' }))
    expect(await screen.findByText('Selecciona un modelo')).toBeInTheDocument()

    await user.selectOptions(screen.getByLabelText('Modelo'), 'churn')
    const filas = screen.getByLabelText('Filas (arreglo JSON)')
    await user.clear(filas)
    await user.type(filas, '[[{{"age": 3}]')
    await user.click(screen.getByRole('button', { name: 'Predecir' }))
    const resultado = await screen.findByTestId('predicciones')
    expect(within(resultado).getByText('Predicciones (modelo v1)')).toBeInTheDocument()
    expect(resultado).toHaveTextContent('1')
    expect(bodies).toEqual([{ model_id: IDS.model, rows: [{ age: 3 }] }])
  })

  it('rechaza filas que no son un arreglo de objetos', async () => {
    const user = userEvent.setup()
    renderRoute('/inference')
    await screen.findByRole('option', { name: 'churn' })
    await user.selectOptions(screen.getByLabelText('Modelo'), 'churn')
    const filas = screen.getByLabelText('Filas (arreglo JSON)')
    await user.clear(filas)
    await user.type(filas, '5')
    await user.click(screen.getByRole('button', { name: 'Predecir' }))
    expect(await screen.findByText('Ingresa un arreglo JSON de filas (objetos)')).toBeInTheDocument()
  })
})

describe('trabajos', () => {
  it('lista y filtra por tipo y estado', async () => {
    const a = enqueueJob('training', {})
    enqueueJob('cleaning', {})
    const user = userEvent.setup()
    renderRoute('/jobs')
    const tabla = await screen.findByRole('table', { name: 'Trabajos' })
    await waitFor(() => expect(within(tabla).getAllByRole('row')).toHaveLength(3))
    expect(within(tabla).getAllByRole('link').map((l) => l.getAttribute('href'))).toContain(`/jobs/${a.id}`)

    await user.selectOptions(screen.getByLabelText('Tipo'), 'training')
    await waitFor(() =>
      expect(within(screen.getByRole('table', { name: 'Trabajos' })).getAllByRole('row')).toHaveLength(2),
    )
    await user.selectOptions(screen.getByLabelText('Estado'), 'failed')
    expect(await screen.findByText('Aún no hay trabajos.')).toBeInTheDocument()
  })

  it('el detalle sigue el progreso hasta completarse y muestra logs y resultado', async () => {
    const job = enqueueJob('training', {})
    renderRoute(`/jobs/${job.id}`)
    expect(await screen.findByText('Completado', {}, { timeout: 8000 })).toBeInTheDocument()
    expect(screen.getByRole('progressbar', { name: 'Progreso del trabajo' })).toHaveAttribute('aria-valuenow', '100')
  }, 10000)

  it('el detalle muestra el error de un trabajo fallido', async () => {
    server.use(
      http.get(`${env.apiUrl}/api/v1/jobs/:jobId`, ({ params }) =>
        HttpResponse.json({
          data: {
            id: params.jobId, type: 'cleaning', status: 'failed', progress: 10, logs: ['paso 1'],
            error: 'boom', payload: {}, result: null,
            created_at: '2026-12-03T10:00:00Z', updated_at: '2026-12-03T10:00:00Z',
          },
        }),
      ),
    )
    renderRoute('/jobs/zzzz')
    expect(await screen.findByText('boom')).toBeInTheDocument()
    expect(screen.getByText('Fallido')).toBeInTheDocument()
    expect(screen.getByText('paso 1')).toBeInTheDocument()
  })
})
