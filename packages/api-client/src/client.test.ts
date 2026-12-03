import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest'
import { ApiError, createApiClient, unwrap } from './client'

const server = setupServer()
beforeAll(() => server.listen({ onUnhandledFrame: 'error' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

const base = 'http://api.test'

describe('createApiClient', () => {
  it('sets the bearer header and unwraps the data envelope', async () => {
    let auth: string | null = null
    server.use(
      http.get(`${base}/api/v1/me`, ({ request }) => {
        auth = request.headers.get('authorization')
        return HttpResponse.json({
          data: { id: '11111111-1111-4111-8111-111111111111', email: 'a@b.c', role: 'analyst' },
        })
      }),
    )
    const client = createApiClient({ baseUrl: base, getAccessToken: () => 'tok' })
    const me = unwrap(await client.GET('/api/v1/me'))
    expect(auth).toBe('Bearer tok')
    expect(me.role).toBe('analyst')
  })

  it('throws ApiError built from the error body', async () => {
    server.use(
      http.get(`${base}/api/v1/datasets`, () =>
        HttpResponse.json({ error: { code: 'forbidden', message: 'nope' } }, { status: 403 }),
      ),
    )
    const client = createApiClient({ baseUrl: base, getAccessToken: () => null })
    const error = await client.GET('/api/v1/datasets').catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ code: 'forbidden', message: 'nope', status: 403 })
  })
})
