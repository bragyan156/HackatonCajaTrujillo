import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { useRole } from '@/features/evidence/test-support'
import { makeForecastBatch } from '@/mocks/risk-handlers'
import { server } from '@/mocks/server'
import { renderRoute } from '@/test/render'

beforeAll(() => {
  // Radix Select needs these browser APIs, which jsdom lacks.
  Element.prototype.hasPointerCapture ??= () => false
  Element.prototype.setPointerCapture ??= () => undefined
  Element.prototype.releasePointerCapture ??= () => undefined
  Element.prototype.scrollIntoView ??= () => undefined
})

const forecastUrl = `${env.apiUrl}/api/v1/risk/forecast`

describe('monitor de riesgos con el modelo de predicción', () => {
  it('muestra las probabilidades que entrega la API y la etiqueta del modelo', async () => {
    const pedidos: URL[] = []
    server.events.on('request:start', ({ request }) => {
      if (new URL(request.url).pathname.endsWith('/risk/forecast')) pedidos.push(new URL(request.url))
    })
    useRole('admin')
    renderRoute('/clima')

    expect(await screen.findByText('Zona Norte · modelo lluvias-2026.12')).toBeInTheDocument()
    // 0.73 (Virú), 0.64 (Chepén), 0.41 (Trujillo), 0.55 (Chiclayo), 0.30 (La Esperanza) -> promedio 0.526
    const promedio = screen.getByText('Probabilidad promedio').parentElement as HTMLElement
    expect(within(promedio).getByText(/53\s?%/)).toBeInTheDocument()
    // Virú, Chepén y Chiclayo superan el 50 %.
    expect(screen.getByText('3 de 5 agencias superan el 50 % de probabilidad de afectación.', { exact: false })).toBeInTheDocument()
    const url = pedidos[0]!
    expect(url.searchParams.get('hazard')).toBe('rainfall')
    expect(url.searchParams.get('horizon_days')).toBe('30')
    expect(url.searchParams.getAll('ubigeo').sort()).toEqual(['130101', '130105', '130401', '131201', '140101'])
  })

  it('el asesor ve solo su agencia con la probabilidad de su distrito', async () => {
    useRole('analyst')
    renderRoute('/clima')
    expect(await screen.findByText('Zona Norte · modelo lluvias-2026.12')).toBeInTheDocument()
    expect(screen.getByText(/La agencia (no )?supera el 50 % de probabilidad de afectación\./)).toBeInTheDocument()
    expect(screen.queryByText(/agencias superan/)).not.toBeInTheDocument()
  })

  it('marca los datos simulados mientras no hay modelo desplegado', async () => {
    server.use(
      http.get(forecastUrl, ({ request }) =>
        HttpResponse.json({
          data: makeForecastBatch(new URL(request.url).searchParams.getAll('ubigeo'), {
            source: 'simulated',
            model_version: 'simulated',
          }),
        }),
      ),
    )
    renderRoute('/clima')
    expect(await screen.findByText('Zona Norte · modelo simulado')).toBeInTheDocument()
    expect(screen.queryByText(/datos de demostración/)).not.toBeInTheDocument()
  })

  it('pide la predicción de nuevo al cambiar el horizonte', async () => {
    const user = userEvent.setup()
    const horizontes: string[] = []
    server.use(
      http.get(forecastUrl, ({ request }) => {
        const url = new URL(request.url)
        horizontes.push(url.searchParams.get('horizon_days') ?? '')
        return HttpResponse.json({ data: makeForecastBatch(url.searchParams.getAll('ubigeo'), { horizon_days: Number(url.searchParams.get('horizon_days')) }) })
      }),
    )
    renderRoute('/clima')
    await screen.findByText('Zona Norte · modelo lluvias-2026.12')
    await user.click(screen.getByRole('combobox', { name: 'Horizonte' }))
    await user.click(await screen.findByRole('option', { name: '7 días' }))
    await waitFor(() => expect(horizontes).toContain('7'))
    expect(await screen.findByRole('heading', { level: 2, name: /próximos 7 días/ })).toBeInTheDocument()
  })

  it('muestra un error claro con Reintentar cuando el modelo falla', async () => {
    const user = userEvent.setup()
    let fallar = true
    server.use(
      http.get(forecastUrl, ({ request }) =>
        fallar
          ? HttpResponse.json({ error: { code: 'risk_model_unavailable', message: 'Could not reach the risk model' } }, { status: 503 })
          : HttpResponse.json({ data: makeForecastBatch(new URL(request.url).searchParams.getAll('ubigeo')) }),
      ),
    )
    renderRoute('/clima')

    expect(await screen.findByText('No pudimos obtener la predicción del modelo')).toBeInTheDocument()
    expect(screen.queryByText('Agencias sobre 50 %')).not.toBeInTheDocument()
    fallar = false
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByText('Zona Norte · modelo lluvias-2026.12')).toBeInTheDocument()
    expect(screen.queryByText('No pudimos obtener la predicción del modelo')).not.toBeInTheDocument()
  })

  it('explica que el peligro aún no tiene modelo', async () => {
    const user = userEvent.setup()
    renderRoute('/clima')
    await screen.findByText('Zona Norte · modelo lluvias-2026.12')
    await user.click(screen.getByRole('combobox', { name: 'Peligro' }))
    await user.click(await screen.findByRole('option', { name: 'Viento costero' }))

    expect(await screen.findByText('Este peligro aún no tiene un modelo de predicción')).toBeInTheDocument()
    expect(screen.queryByText('No pudimos obtener la predicción del modelo')).not.toBeInTheDocument()
    expect(screen.queryByText('Probabilidad promedio')).not.toBeInTheDocument()
  })
})
