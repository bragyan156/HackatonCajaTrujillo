import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useRole } from '@/features/evidence/test-support'
import { renderRoute } from '@/test/render'

beforeAll(() => {
  // Radix Select needs these browser APIs, which jsdom lacks.
  Element.prototype.hasPointerCapture ??= () => false
  Element.prototype.setPointerCapture ??= () => undefined
  Element.prototype.releasePointerCapture ??= () => undefined
  Element.prototype.scrollIntoView ??= () => undefined
})

describe('resumen del jefe de zona', () => {
  it('muestra el mapa antes de la lista de asesores', async () => {
    useRole('admin')
    renderRoute('/dashboard')

    const mapa = await screen.findByRole('heading', { name: 'Agencias en el territorio' })
    const equipo = screen.getByRole('heading', { name: 'Equipo de asesores' })
    expect(mapa.compareDocumentPosition(equipo) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('lista solo los asesores de la agencia elegida en el mapa', async () => {
    const user = userEvent.setup()
    useRole('admin')
    renderRoute('/dashboard')

    const lista = await screen.findByRole('list', { name: 'Asesores de la zona' })
    expect(within(lista).getAllByRole('listitem')).toHaveLength(1)
    expect(within(lista).getByText('Marisol Peña')).toBeInTheDocument()

    await user.click(screen.getByRole('combobox', { name: 'Consultar agencia' }))
    await user.click(await screen.findByRole('option', { name: 'Chepén' }))

    expect(within(lista).getAllByRole('listitem')).toHaveLength(1)
    expect(within(lista).getByText('Carlos Medina')).toBeInTheDocument()
    expect(within(lista).queryByText('Marisol Peña')).not.toBeInTheDocument()
  })
})
