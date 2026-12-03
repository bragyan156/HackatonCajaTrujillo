import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, type RenderResult } from '@testing-library/react'
import type { ReactElement } from 'react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { routes } from '@/app/router'
import { AuthContext } from '@/features/auth/hooks/auth-context'
import type { AuthContextValue, Session } from '@/features/auth/types'

export function createTestQueryClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
}

export const fakeSession = {
  access_token: 'test-token',
  user: { id: '00000000-0000-4000-8000-000000000001', email: 'analyst@example.com' },
} as unknown as Session

export function authValue(session: Session | null, loading = false): AuthContextValue {
  return {
    session,
    loading,
    signIn: async () => undefined,
    signOut: async () => undefined,
  }
}

interface Options {
  session?: Session | null
  loading?: boolean
}

/** Renders the real route tree at `path` with a fake auth session and a fresh QueryClient. */
export function renderRoute(
  path: string,
  { session = fakeSession, loading = false }: Options = {},
): RenderResult {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  return render(
    <QueryClientProvider client={createTestQueryClient()}>
      <AuthContext.Provider value={authValue(session, loading)}>
        <RouterProvider router={router} />
      </AuthContext.Provider>
    </QueryClientProvider>,
  )
}

/** Renders a standalone element (hooks/components) with a fresh QueryClient. */
export function renderWithQuery(ui: ReactElement): RenderResult {
  return render(<QueryClientProvider client={createTestQueryClient()}>{ui}</QueryClientProvider>)
}

export function queryWrapper() {
  const client = createTestQueryClient()
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>
  }
}
