import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { routes } from '@/app/router'
import { AuthProvider } from '@/providers/auth-provider'
import { env } from '@/lib/env'
import { server } from '@/mocks/server'
import type { Session } from '@/features/auth/types'

const auth = vi.hoisted(() => {
  const state = { session: null as unknown, listeners: new Set<(s: unknown) => void>() }
  const set = (s: unknown) => {
    state.session = s
    state.listeners.forEach((l) => l(s))
  }
  return { state, set }
})

vi.mock('@/features/auth/api/auth-api', () => ({
  getSession: vi.fn(async () => auth.state.session),
  onSessionChange: vi.fn((cb: (s: unknown) => void) => {
    auth.state.listeners.add(cb)
    return () => auth.state.listeners.delete(cb)
  }),
  signInWithPassword: vi.fn(async (email: string) => {
    auth.set({ access_token: 't', user: { id: 'u1', email } })
  }),
  signOut: vi.fn(async () => auth.set(null)),
}))

const authApi = await import('@/features/auth/api/auth-api')

const session = {
  access_token: 't',
  user: { id: 'u1', email: 'persona@cajatrujillo.test' },
} as unknown as Session

function useRole(role: 'admin' | 'analyst' | 'viewer') {
  server.use(
    http.get(`${env.apiUrl}/api/v1/me`, () =>
      HttpResponse.json({ data: { id: 'u1', email: 'persona@cajatrujillo.test', role } }),
    ),
  )
}

function renderApp(path: string, current: Session | null) {
  auth.state.session = current
  auth.state.listeners.clear()
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <QueryClientProvider
      client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}
    >
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </QueryClientProvider>,
  )
  return router
}

describe('acceso y perfil real', () => {
  it('redirige a /login sin sesión', async () => {
    const router = renderApp('/cartera', null)
    expect(await screen.findByRole('heading', { name: 'Iniciar sesión' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
  })

  it('el formulario inicia sesión con Supabase y aterriza en /dashboard', async () => {
    useRole('analyst')
    const router = renderApp('/login', null)
    await userEvent.type(await screen.findByLabelText('Correo'), 'persona@cajatrujillo.test')
    await userEvent.type(screen.getByLabelText('Contraseña'), 'secreta')
    await userEvent.click(screen.getByRole('button', { name: 'Iniciar sesión' }))
    expect(authApi.signInWithPassword).toHaveBeenCalledWith('persona@cajatrujillo.test', 'secreta')
    expect(await screen.findByRole('heading', { name: 'Tu trabajo de hoy' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('explica el error de acceso en español y conserva los campos', async () => {
    vi.mocked(authApi.signInWithPassword).mockRejectedValueOnce(new Error('Invalid login credentials'))
    renderApp('/login', null)
    await userEvent.type(await screen.findByLabelText('Correo'), 'persona@cajatrujillo.test')
    await userEvent.type(screen.getByLabelText('Contraseña'), 'mala')
    await userEvent.click(screen.getByRole('button', { name: 'Iniciar sesión' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('El correo o la contraseña no coinciden. Revísalos e inténtalo de nuevo.')
    expect(screen.getByLabelText('Correo')).toHaveValue('persona@cajatrujillo.test')
    expect(screen.getByLabelText('Contraseña')).toHaveValue('mala')
  })

  afterEach(() => localStorage.clear())

  it('admin ve el panel del jefe', async () => {
    useRole('admin')
    renderApp('/dashboard', session)
    expect(
      await screen.findByRole('heading', { name: 'Estado general de la cartera' }),
    ).toBeInTheDocument()
  })

  it('ofrece un acceso por teclado al contenido y nombra la navegación móvil', async () => {
    useRole('admin')
    renderApp('/dashboard', session)
    await screen.findByRole('heading', { name: 'Estado general de la cartera' })
    expect(screen.getByRole('link', { name: 'Ir al contenido' })).toHaveAttribute('href', '#contenido-principal')
    expect(screen.getByRole('main')).toHaveAttribute('id', 'contenido-principal')
    expect(screen.getByRole('main')).toHaveAttribute('tabindex', '-1')
    expect(screen.getByRole('navigation', { name: 'Navegación móvil' })).toBeInTheDocument()
  })

  it('analyst ve el panel del asesor', async () => {
    useRole('analyst')
    renderApp('/dashboard', session)
    expect(await screen.findByRole('heading', { name: 'Tu trabajo de hoy' })).toBeInTheDocument()
    expect(screen.queryByText('Solo lectura')).not.toBeInTheDocument()
  })

  it('viewer ve el panel del asesor en modo solo lectura', async () => {
    useRole('viewer')
    renderApp('/dashboard', session)
    expect(await screen.findByRole('heading', { name: 'Tu trabajo de hoy' })).toBeInTheDocument()
    expect(screen.getByText('Solo lectura')).toBeInTheDocument()
  })

  it('el encabezado muestra el correo real y Cerrar sesión vuelve a /login', async () => {
    useRole('admin')
    const router = renderApp('/dashboard', session)
    await userEvent.click(await screen.findByRole('button', { name: /persona@cajatrujillo\.test/ }))
    await userEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }))
    expect(authApi.signOut).toHaveBeenCalled()
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    expect(await screen.findByRole('heading', { name: 'Iniciar sesión' })).toBeInTheDocument()
  })

  it('sin datos de ejemplo, avisa que la cartera no cargó en vez de inventarla', async () => {
    env.datosDeEjemplo = false
    try {
      useRole('admin')
      renderApp('/dashboard', session)
      expect(await screen.findByText('No pudimos cargar la cartera')).toBeInTheDocument()
      expect(
        screen.queryByRole('heading', { name: 'Estado general de la cartera' }),
      ).not.toBeInTheDocument()
    } finally {
      env.datosDeEjemplo = true
    }
  })

  it('mantiene el escenario de referencia aunque haya una selección anterior', async () => {
    useRole('admin')
    localStorage.setItem('cauce.escenario.v1', 'esc-2026-moderado')
    renderApp('/dashboard', session)
    expect(
      await screen.findByRole('heading', { name: 'Estado general de la cartera' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Lluvias intensas, severidad fuerte')).toBeInTheDocument()
  })
})
