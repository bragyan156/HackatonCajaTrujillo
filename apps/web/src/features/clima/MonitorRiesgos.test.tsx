import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { useRole } from '@/features/evidence/test-support'
import { makePortfolioMonitor } from '@/mocks/portfolio-handlers'
import { server } from '@/mocks/server'
import { renderRoute } from '@/test/render'

beforeAll(() => {
  // Radix Select needs these browser APIs, which jsdom lacks.
  Element.prototype.hasPointerCapture ??= () => false
  Element.prototype.setPointerCapture ??= () => undefined
  Element.prototype.releasePointerCapture ??= () => undefined
  Element.prototype.scrollIntoView ??= () => undefined
})

const monitorUrl = `${env.apiUrl}/api/v1/portfolio/monitor`
const ETIQUETA = 'Zona Norte · modelo de lluvias · datos hasta diciembre 2025'

describe('monitor de riesgos con el modelo de lluvias', () => {
  it('muestra las probabilidades por agencia que entrega la API', async () => {
    useRole('admin')
    renderRoute('/clima')

    expect(await screen.findByText(ETIQUETA)).toBeInTheDocument()
    const promedio = screen.getByText('Probabilidad promedio').parentElement as HTMLElement
    expect(within(promedio).getByText(/53\s?%/)).toBeInTheDocument()
    expect(screen.getByText('3 de 5 agencias superan el 50 % de probabilidad de afectación.', { exact: false })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Fuentes públicas' })).not.toBeInTheDocument()
  })

  it('el asesor ve solo su agencia', async () => {
    useRole('analyst')
    renderRoute('/clima')
    expect(await screen.findByText(ETIQUETA)).toBeInTheDocument()
    expect(screen.getByText(/La agencia (no )?supera el 50 % de probabilidad de afectación\./)).toBeInTheDocument()
    expect(screen.queryByText(/agencias superan/)).not.toBeInTheDocument()
  })

  it('pide la predicción de nuevo al cambiar el horizonte', async () => {
    const user = userEvent.setup()
    const pedidos: string[] = []
    server.use(
      http.get(monitorUrl, ({ request }) => {
        const meses = new URL(request.url).searchParams.get('meses') ?? ''
        pedidos.push(meses)
        return HttpResponse.json({ data: makePortfolioMonitor(Number(meses)) })
      }),
    )
    renderRoute('/clima')
    await screen.findByText(ETIQUETA)
    await user.click(screen.getByRole('combobox', { name: 'Horizonte' }))
    await user.click(await screen.findByRole('option', { name: '6 meses' }))
    await waitFor(() => expect(pedidos).toContain('6'))
    expect(await screen.findByRole('heading', { level: 2, name: /próximos 6 meses/ })).toBeInTheDocument()
  })

  it('muestra un error claro con Reintentar cuando el modelo falla', async () => {
    const user = userEvent.setup()
    let fallar = true
    server.use(
      http.get(monitorUrl, () =>
        fallar
          ? HttpResponse.json({ error: { code: 'portfolio_not_found', message: 'No forecast' } }, { status: 404 })
          : HttpResponse.json({ data: makePortfolioMonitor(3) }),
      ),
    )
    renderRoute('/clima')

    expect(await screen.findByText('No pudimos obtener la predicción del modelo')).toBeInTheDocument()
    fallar = false
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByText(ETIQUETA)).toBeInTheDocument()
  })
})
