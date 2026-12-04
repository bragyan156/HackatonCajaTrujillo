import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderRoute } from '@/test/render'
import { useRole } from '@/features/evidence/test-support'

describe('cartera y expediente continuo', () => {
  it('muestra el riesgo en su columna y el lugar bajo el negocio', async () => {
    useRole('admin')
    renderRoute('/cartera')
    const tabla = await screen.findByRole('table', { name: 'Clientes de cartera' })
    expect(within(tabla).getAllByRole('columnheader').map((c) => c.textContent)).toEqual([
      'Negocio', 'Riesgo', 'Asesor', 'Deuda pendiente', 'Expediente',
    ])
    const fila = within(tabla).getByText('Bodega Santa Rosa').closest('tr')!
    const celdas = within(fila).getAllByRole('cell')
    expect(celdas[0]).toHaveTextContent('CL-004821')
    expect(celdas[0]).toHaveTextContent('Laredo')
    expect(celdas[0]).not.toHaveTextContent('Crítico')
    expect(celdas[1]).toHaveTextContent('Crítico')
  })

  it('coloca los estados en el encabezado y conserva todas las secciones al navegar', async () => {
    useRole('admin')
    const user = userEvent.setup()
    renderRoute('/cartera?cliente=CL-004821')
    const panel = await screen.findByRole('dialog', { name: 'Bodega Santa Rosa' })
    const encabezado = panel.querySelector('header')!
    expect(within(encabezado).getByText('Crítico')).toBeInTheDocument()
    expect(within(encabezado).getByText('Pendiente')).toBeInTheDocument()
    expect(within(panel).queryByRole('heading', { name: 'Crédito' })).not.toBeInTheDocument()
    const indice = within(panel).getByRole('navigation', { name: 'Secciones del expediente' })
    await user.click(within(indice).getByRole('link', { name: 'Deuda' }))
    expect(within(indice).getByRole('link', { name: 'Deuda' })).toHaveAttribute('aria-current', 'location')
    expect(within(panel).getByRole('heading', { name: 'Negocio y atención' })).toBeInTheDocument()
    expect(within(panel).getByRole('heading', { name: 'Estado de la deuda' })).toBeInTheDocument()
  })
})
