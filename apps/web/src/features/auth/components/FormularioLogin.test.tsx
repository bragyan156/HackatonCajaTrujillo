import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { FormularioLogin } from './FormularioLogin'

describe('formulario de acceso', () => {
  it('permite mostrar y ocultar la contraseña sin cambiar su valor', async () => {
    const user = userEvent.setup()
    render(<FormularioLogin onSubmit={vi.fn()} />)
    const campo = screen.getByLabelText('Contraseña', { exact: true })
    await user.type(campo, 'clave-de-prueba')

    await user.click(screen.getByRole('button', { name: 'Mostrar contraseña' }))
    expect(campo).toHaveAttribute('type', 'text')
    expect(campo).toHaveValue('clave-de-prueba')
    expect(screen.getByRole('button', { name: 'Ocultar contraseña' })).toHaveAttribute('aria-pressed', 'true')

    await user.click(screen.getByRole('button', { name: 'Ocultar contraseña' }))
    expect(campo).toHaveAttribute('type', 'password')
  })

  it('conecta los errores con sus campos y enfoca el primero que necesita corrección', async () => {
    const user = userEvent.setup()
    const enviar = vi.fn()
    render(<FormularioLogin onSubmit={enviar} />)
    await user.click(screen.getByRole('button', { name: 'Iniciar sesión' }))

    const correo = screen.getByLabelText('Correo', { exact: true })
    const clave = screen.getByLabelText('Contraseña', { exact: true })
    await waitFor(() => expect(correo).toHaveFocus())
    expect(correo).toHaveAccessibleDescription('Ingresa un correo válido')
    expect(clave).toHaveAccessibleDescription('Ingresa tu contraseña')
    expect(enviar).not.toHaveBeenCalled()
  })

  it('informa del envío, evita duplicarlo y conserva los valores', async () => {
    const user = userEvent.setup()
    let completar!: () => void
    const enviar = vi.fn(() => new Promise<void>((resolve) => { completar = resolve }))
    render(<FormularioLogin onSubmit={enviar} />)
    await user.type(screen.getByLabelText('Correo', { exact: true }), 'cuenta@cajatrujillo.test')
    await user.type(screen.getByLabelText('Contraseña', { exact: true }), 'clave-de-prueba')
    await user.click(screen.getByRole('button', { name: 'Iniciar sesión' }))

    expect(screen.getByRole('button', { name: 'Iniciando sesión' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Iniciando sesión' })).toHaveAttribute('aria-busy', 'true')
    expect(enviar).toHaveBeenCalledOnce()
    completar()
    await waitFor(() => expect(screen.getByRole('button', { name: 'Iniciar sesión' })).toBeEnabled())
    expect(screen.getByLabelText('Correo', { exact: true })).toHaveValue('cuenta@cajatrujillo.test')
  })
})
