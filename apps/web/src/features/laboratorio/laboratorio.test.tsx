import { screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { IDS } from '@/mocks/db'
import { enqueueJob } from '@/mocks/handlers'
import { server } from '@/mocks/server'
import { renderRoute } from '@/test/render'

type Role = 'admin' | 'analyst' | 'viewer'

function useRole(role: Role) {
  server.use(
    http.get(`${env.apiUrl}/api/v1/me`, () =>
      HttpResponse.json({ data: { id: IDS.user, email: 'persona@cajatrujillo.test', role } }),
    ),
  )
}

const ENTRADAS = [
  ['/datasets', 'Datasets'],
  ['/sources', 'Fuentes'],
  ['/extractions', 'Extracción'],
  ['/cleaning', 'Limpieza'],
  ['/training', 'Entrenamiento'],
  ['/models', 'Modelos'],
  ['/inference', 'Inferencia'],
  ['/jobs', 'Trabajos'],
] as const

describe('grupo Laboratorio ML en el menú', () => {
  it.each([
    ['admin', 'jefe'],
    ['analyst', 'asesor'],
    ['viewer', 'asesor de solo lectura'],
  ] as const)('lo muestra con sus 8 entradas al rol %s (%s)', async (role, _perfil) => {
    useRole(role)
    renderRoute('/dashboard')
    const menu = await screen.findByRole('navigation', { name: 'Módulos' })
    expect(within(menu).getByText('Laboratorio ML')).toBeInTheDocument()
    for (const [ruta, etiqueta] of ENTRADAS) {
      expect(within(menu).getByRole('link', { name: etiqueta })).toHaveAttribute('href', ruta)
    }
  })

  it('mantiene los módulos de CAUCE antes del laboratorio', async () => {
    renderRoute('/dashboard')
    const menu = await screen.findByRole('navigation', { name: 'Módulos' })
    const nombres = within(menu).getAllByRole('link').map((l) => l.getAttribute('aria-label'))
    expect(nombres.slice(0, 5)).toEqual(['Resumen', 'Monitor de riesgos', 'Simulador', 'Cartera', 'Gestiones'])
    expect(nombres.slice(-8)).toEqual(ENTRADAS.map(([, e]) => e))
  })
})

describe('rutas del laboratorio dentro del layout', () => {
  it.each([
    ['/datasets', 'Datasets'],
    ['/sources', 'Fuentes de datos'],
    ['/extractions', 'Extracción'],
    ['/cleaning', 'Limpieza'],
    ['/training', 'Entrenamiento'],
    ['/models', 'Registro de modelos'],
    ['/inference', 'Inferencia'],
    ['/jobs', 'Trabajos'],
  ])('%s muestra el encabezado "%s"', async (ruta, titulo) => {
    renderRoute(ruta)
    expect(await screen.findByRole('heading', { level: 1, name: titulo })).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: 'Módulos' })).toBeInTheDocument()
  })

  it('/datasets/:id muestra el nombre del dataset', async () => {
    renderRoute(`/datasets/${IDS.dataset}`)
    expect(await screen.findByRole('heading', { level: 1, name: 'Customers' })).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: 'Módulos' })).toBeInTheDocument()
  })

  it('/jobs/:id muestra el trabajo y su estado', async () => {
    const job = enqueueJob('training', {})
    renderRoute(`/jobs/${job.id}`)
    expect(await screen.findByRole('heading', { level: 1, name: 'Trabajo' })).toBeInTheDocument()
    expect(screen.getByText(job.id)).toBeInTheDocument()
    expect(await screen.findByRole('progressbar', { name: 'Progreso del trabajo' })).toBeInTheDocument()
  })
})

describe('perfil de solo lectura (viewer)', () => {
  const AVISO = 'Tu perfil es de solo lectura: puedes consultar, pero no crear ni modificar.'

  it.each([
    ['/datasets', 'Customers', 'Crear dataset'],
    ['/sources', 'Public CSV', 'Agregar fuente'],
    ['/extractions', 'Extracción', 'Iniciar extracción'],
    ['/cleaning', 'Limpieza', 'Guardar pipeline'],
    ['/training', 'Entrenamiento', 'Iniciar entrenamiento'],
  ])('%s oculta la acción "%s"', async (ruta, _espera, accion) => {
    useRole('viewer')
    renderRoute(ruta)
    expect(await screen.findByText(AVISO)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: accion })).not.toBeInTheDocument()
  })

  it('el detalle del dataset no ofrece subir CSV', async () => {
    useRole('viewer')
    renderRoute(`/datasets/${IDS.dataset}`)
    await screen.findByRole('heading', { level: 1, name: 'Customers' })
    expect(screen.getByText(AVISO)).toBeInTheDocument()
    expect(screen.queryByLabelText('Archivo CSV')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Subir CSV' })).not.toBeInTheDocument()
  })

  it('el registro de modelos deshabilita Promover y Archivar', async () => {
    useRole('viewer')
    renderRoute('/models')
    expect(await screen.findByRole('button', { name: 'Promover churn v1' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Archivar churn v1' })).toBeDisabled()
  })

  it('el analista sí ve las acciones de escritura', async () => {
    useRole('analyst')
    renderRoute('/datasets')
    expect(await screen.findByRole('button', { name: 'Crear dataset' })).toBeEnabled()
    expect(screen.queryByText(AVISO)).not.toBeInTheDocument()
  })
})
