import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { useRole } from '@/features/evidence/test-support'
import { server } from '@/mocks/server'
import { renderRoute } from '@/test/render'

beforeAll(() => {
  // Radix Select needs these browser APIs, which jsdom lacks.
  Element.prototype.hasPointerCapture ??= () => false
  Element.prototype.setPointerCapture ??= () => undefined
  Element.prototype.releasePointerCapture ??= () => undefined
  Element.prototype.scrollIntoView ??= () => undefined
})

const base = `${env.apiUrl}/api/v1/credit-risk/forecast`

function registrarPedidos() {
  const pedidos: URL[] = []
  server.events.on('request:start', ({ request }) => {
    const url = new URL(request.url)
    if (url.pathname.includes('/credit-risk/')) pedidos.push(url)
  })
  return pedidos
}

function seccion() {
  return screen.getByRole('region', { name: 'Pronóstico de provisiones por clima' })
}

describe('pronóstico de provisiones en reportes', () => {
  it('muestra las cifras y las zonas que entrega la API para los próximos 3 meses', async () => {
    const pedidos = registrarPedidos()
    useRole('admin')
    renderRoute('/reportes')

    const gasto = (await screen.findByText('Gasto esperado en provisiones')).parentElement as HTMLElement
    // 25 000 × 3 meses
    expect(within(gasto).getByText(/75[\s,.]?000/)).toBeInTheDocument()
    const afectados = screen.getByText('Clientes afectados', { selector: 'p' }).parentElement as HTMLElement
    expect(within(afectados).getByText('255')).toBeInTheDocument()
    expect(within(seccion()).getByText(/Ene 2026 – mar 2026 · datos hasta dic 2025/i)).toBeInTheDocument()

    // El ranking muestra las cifras sin desplegar todas las columnas.
    expect(within(seccion()).getByRole('list', { name: 'Distritos por gasto esperado' })).toBeInTheDocument()
    await userEvent.click(within(seccion()).getByText('Ver tabla de distritos'))
    // Las zonas se ordenan por gasto esperado: Virú (18 000) antes que Trujillo (4 000).
    const filas = within(within(seccion()).getByRole('table')).getAllByRole('row').slice(1)
    expect(filas).toHaveLength(2)
    expect(within(filas[0]!).getAllByRole('cell')[0]).toHaveTextContent('VIRU')
    expect(within(filas[0]!).getByText('Crítico')).toBeInTheDocument()
    expect(within(filas[0]!).getByText('81 %')).toBeInTheDocument()
    expect(within(filas[1]!).getAllByRole('cell')[0]).toHaveTextContent('TRUJILLO')
    expect(within(filas[1]!).getByText('Alto')).toBeInTheDocument()
    // La Esperanza no tiene gasto esperado: no aparece entre las zonas con impacto.
    expect(within(seccion()).queryByText(/LA ESPERANZA/)).not.toBeInTheDocument()

    const zonas = pedidos.find((u) => u.pathname.endsWith('/forecast/zones'))!
    expect(zonas.searchParams.get('meses')).toBe('3')
    expect(zonas.searchParams.get('solo_con_clientes')).toBe('true')
    expect(pedidos.find((u) => u.pathname.endsWith('/forecast/summary'))!.searchParams.get('meses')).toBe('3')
  })

  it('al cambiar la ventana vuelve a pedir el pronóstico para esos meses', async () => {
    const pedidos = registrarPedidos()
    useRole('admin')
    const user = userEvent.setup()
    renderRoute('/reportes')
    await screen.findByText('Gasto esperado en provisiones')

    await user.click(screen.getByRole('combobox', { name: 'Ventana del pronóstico' }))
    await user.click(await screen.findByRole('option', { name: 'Próximos 6 meses' }))

    const gasto = screen.getByText('Gasto esperado en provisiones').parentElement as HTMLElement
    expect(await within(gasto).findByText(/150[\s,.]?000/)).toBeInTheDocument()
    expect(pedidos.filter((u) => u.pathname.endsWith('/forecast/summary')).map((u) => u.searchParams.get('meses'))).toEqual(['3', '6'])
  })

  it('si la API falla muestra el error y permite reintentar', async () => {
    let fallar = true
    server.use(
      http.get(`${base}/summary`, () =>
        fallar
          ? HttpResponse.json({ error: { code: 'forecast_not_found', message: 'No hay pronóstico' } }, { status: 404 })
          : undefined,
      ),
    )
    useRole('admin')
    const user = userEvent.setup()
    renderRoute('/reportes')

    const region = await screen.findByRole('region', { name: 'Pronóstico de provisiones por clima' })
    expect(await within(region).findByText('No pudimos cargar el pronóstico de provisiones')).toBeInTheDocument()
    fallar = false
    await user.click(within(region).getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByText('Gasto esperado en provisiones')).toBeInTheDocument()
  })
})
