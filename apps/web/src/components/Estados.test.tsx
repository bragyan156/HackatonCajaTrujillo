import { render, screen } from '@testing-library/react'
import { Cargando } from './Estados'

describe('carga con la marca de CAUCE', () => {
  it('anuncia la tarea sin repetir el nombre del logo ni simular un porcentaje', () => {
    const { container } = render(<Cargando etiqueta="Cargando tu perfil" />)

    expect(screen.getByRole('status')).toHaveTextContent('Cargando tu perfil')
    expect(screen.getByRole('status')).toHaveAttribute('aria-live', 'polite')
    expect(screen.getByRole('status')).toHaveAttribute('aria-atomic', 'true')
    expect(screen.getByRole('status')).not.toHaveClass('carga-cauce--pantalla')
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
    expect(screen.queryByRole('img')).not.toBeInTheDocument()
    expect(container.querySelectorAll('img')).toHaveLength(2)
    container.querySelectorAll('img').forEach((imagen) => {
      expect(imagen).toHaveAttribute('alt', '')
      expect(imagen.getAttribute('src')).toContain('cauce-logo.png')
    })
  })

  it('permite ocupar la pantalla durante el arranque sin cambiar el estado anunciado', () => {
    render(<Cargando etiqueta="Verificando sesión" pantallaCompleta />)

    expect(screen.getByRole('status')).toHaveClass('carga-cauce--pantalla')
    expect(screen.getByRole('status')).toHaveTextContent('Verificando sesión')
  })

  it('usa un mensaje por defecto y mantiene el logo visible sin depender de JavaScript', () => {
    const { container } = render(<Cargando />)

    expect(screen.getByRole('status')).toHaveTextContent('Cargando datos')
    expect(container.querySelector('.carga-cauce__base')).toBeInTheDocument()
    expect(container.querySelector('.carga-cauce__revelado')).toHaveAttribute('aria-hidden', 'true')
  })
})
