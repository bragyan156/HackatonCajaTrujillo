import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderRoute } from '@/test/render'
import { useRole } from '@/features/evidence/test-support'

describe('reportes por tarea', () => {
  it('abre el pronóstico y separa gestión y evidencias sin eliminar su información', async () => {
    useRole('admin')
    const user = userEvent.setup()
    renderRoute('/reportes')
    expect(await screen.findByRole('tab', { name: 'Pronóstico' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('region', { name: 'Pronóstico de provisiones por clima' })).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Atención por agencia' })).not.toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: 'Gestión' }))
    const atencion = screen.getByRole('region', { name: 'Atención por agencia' })
    expect(within(atencion).getAllByRole('meter').length).toBeGreaterThan(0)
    expect(within(atencion).getByRole('table')).not.toBeVisible()
    await user.click(within(atencion).getByText('Ver tabla de agencias'))
    expect(within(atencion).getByRole('table', { name: 'Atención por agencia' })).toBeVisible()

    await user.click(screen.getByRole('tab', { name: 'Evidencias' }))
    expect(await screen.findByRole('region', { name: 'Evidencia de la zona' })).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Pronóstico de provisiones por clima' })).not.toBeInTheDocument()
  })
})
