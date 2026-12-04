import { http, HttpResponse } from 'msw'
import { env } from '@/lib/env'
import { server } from '@/mocks/server'

/** Makes `/me` answer with the given role, as the signed-in session. */
export function useRole(role: 'admin' | 'analyst' | 'viewer') {
  server.use(
    http.get(`${env.apiUrl}/api/v1/me`, () =>
      HttpResponse.json({ data: { id: 'u1', email: 'persona@cajatrujillo.test', role } }),
    ),
  )
}

/** Collects `METHOD /path` of every non-GET request the app makes. */
export function recordWrites(): string[] {
  const calls: string[] = []
  server.events.on('request:start', ({ request }) => {
    if (request.method !== 'GET') calls.push(`${request.method} ${new URL(request.url).pathname}`)
  })
  return calls
}

export function image(name = 'foto.jpg', type = 'image/jpeg', size = 10): File {
  return new File([new Uint8Array(size)], name, { type })
}
