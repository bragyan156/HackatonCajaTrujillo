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

function useRole(role: string) {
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
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </QueryClientProvider>,
  )
  return { router, queryClient }
}

describe('cerrar sesión y roles desconocidos', () => {
  it('al cerrar sesión borra el perfil en caché y los datos locales de CAUCE', async () => {
    useRole('admin')
    localStorage.setItem('cauce.gestiones.v1', '{"CL-1":{}}')
    localStorage.setItem('cauce.escenario.v1', 'esc-2026-moderado')
    localStorage.setItem('otra.app', 'se queda')
    const { router, queryClient } = renderApp('/dashboard', session)
    expect(await screen.findByRole('heading', { name: 'Estado general de la cartera' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /persona@cajatrujillo\.test/ }))
    await userEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }))

    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    expect(authApi.signOut).toHaveBeenCalled()
    expect(queryClient.getQueryData(['me'])).toBeUndefined()
    expect(Object.keys(localStorage).filter((k) => k.startsWith('cauce.'))).toEqual([])
    expect(localStorage.getItem('otra.app')).toBe('se queda')
  })

  it('quien entra después no ve el perfil del usuario anterior', async () => {
    useRole('admin')
    renderApp('/dashboard', session)
    expect(await screen.findByRole('heading', { name: 'Estado general de la cartera' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /persona@cajatrujillo\.test/ }))
    await userEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }))
    await screen.findByRole('heading', { name: 'Iniciar sesión' })

    useRole('viewer')
    await userEvent.type(screen.getByLabelText('Correo'), 'lector@cajatrujillo.test')
    await userEvent.type(screen.getByLabelText('Contraseña'), 'secreta')
    await userEvent.click(screen.getByRole('button', { name: 'Iniciar sesión' }))

    expect(await screen.findByRole('heading', { name: 'Tu trabajo de hoy' })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Estado general de la cartera' })).not.toBeInTheDocument()
    expect(screen.getByText('Solo lectura')).toBeInTheDocument()
  })

  it('un rol desconocido entra en solo lectura', async () => {
    useRole('auditor')
    renderApp('/dashboard', session)
    expect(await screen.findByRole('heading', { name: 'Tu trabajo de hoy' })).toBeInTheDocument()
    expect(screen.getByText('Solo lectura')).toBeInTheDocument()
  })

  it('si el perfil no carga, permite cerrar sesión', async () => {
    server.use(http.get(`${env.apiUrl}/api/v1/me`, () => HttpResponse.json({}, { status: 500 })))
    const { router } = renderApp('/dashboard', session)
    await userEvent.click(await screen.findByRole('button', { name: 'Cerrar sesión' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
  })

  it('explica cómo recuperar una sesión rechazada sin atribuir el fallo a la conexión', async () => {
    server.use(http.get(`${env.apiUrl}/api/v1/me`, () => HttpResponse.json(
      { error: { code: 'unauthorized', message: 'Invalid or expired access token' } },
      { status: 401 },
    )))
    renderApp('/dashboard', session)
    expect(await screen.findByText('Tu sesión no es válida')).toBeInTheDocument()
    expect(screen.getByText('Cierra sesión y vuelve a entrar con tu cuenta.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Cerrar sesión' })).toBeInTheDocument()
  })

  it('el destino tras iniciar sesión no puede salir del sitio', async () => {
    const { router } = renderApp('/login', null)
    await router.navigate('/login', { state: { from: '//otro-sitio.test/robar' } })
    await userEvent.type(screen.getByLabelText('Correo'), 'persona@cajatrujillo.test')
    await userEvent.type(screen.getByLabelText('Contraseña'), 'secreta')
    await userEvent.click(screen.getByRole('button', { name: 'Iniciar sesión' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/dashboard'))
  })
})
