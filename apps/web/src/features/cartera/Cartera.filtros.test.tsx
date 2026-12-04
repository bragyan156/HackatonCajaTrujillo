import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderRoute } from '@/test/render'
import { useRole } from '@/features/evidence/test-support'

describe('filtros de cartera', () => {
  it('permite recuperar la lista cuando una búsqueda no encuentra clientes', async () => {
    useRole('admin')
    const user = userEvent.setup()
    renderRoute('/cartera')
    const buscar = await screen.findByLabelText('Buscar negocio o cliente')
    await user.type(buscar, 'negocio-que-no-existe')
    expect(await screen.findByText('Sin clientes para estos filtros')).toBeInTheDocument()
    expect(buscar).toHaveValue('negocio-que-no-existe')
    await user.click(screen.getByRole('button', { name: 'Restablecer filtros' }))
    expect(buscar).toHaveValue('')
    expect(screen.queryByText('Sin clientes para estos filtros')).not.toBeInTheDocument()
  })
})
