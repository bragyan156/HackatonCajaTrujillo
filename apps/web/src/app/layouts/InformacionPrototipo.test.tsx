import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderRoute } from '@/test/render'
import { useRole } from '@/features/evidence/test-support'

describe('información del prototipo', () => {
  it('explica que la cartera sale de la base de datos y nombra los supuestos fijos', async () => {
    useRole('admin')
    const user = userEvent.setup()
    renderRoute('/dashboard')
    await user.click(await screen.findByRole('button', { name: 'Información del prototipo' }))
    const info = screen.getByRole('dialog', { name: 'Información del prototipo' })
    expect(info).toHaveTextContent('Todos los datos son sintéticos')
    expect(info).toHaveTextContent('base de datos')
    expect(info).toHaveTextContent('12 contactos por asesor a la semana')
    expect(info).toHaveTextContent('Las evidencias (fotos y documentos) se guardan en el servidor')
    expect(info).not.toHaveTextContent(/datos de demostración|10 000 créditos|4 asesores/)
    expect(within(info).getByText(/se guardan en este navegador/)).toBeInTheDocument()
  })

  it('los reportes no llaman demostración a la cartera de la base de datos', async () => {
    useRole('admin')
    renderRoute('/reportes')
    expect(await screen.findByText('Cartera sintética · base de datos')).toBeInTheDocument()
    expect(screen.queryByText(/demostración/)).not.toBeInTheDocument()
  })
})
