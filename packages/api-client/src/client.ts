import createClient, { type Client, type Middleware } from 'openapi-fetch'
import type { components, paths } from './schema'

type ErrorBody = components['schemas']['ErrorResponse']

/** Typed error thrown for every non-2xx response (built from the C1 error body). */
export class ApiError extends Error {
  readonly code: string
  readonly status: number

  constructor(code: string, message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

export interface CreateApiClientOptions {
  baseUrl: string
  getAccessToken: () => string | null | undefined | Promise<string | null | undefined>
  fetch?: typeof globalThis.fetch
}

export type ApiClient = Client<paths>

function isErrorBody(value: unknown): value is ErrorBody {
  if (typeof value !== 'object' || value === null || !('error' in value)) return false
  const error = (value as { error: unknown }).error
  return typeof error === 'object' && error !== null && 'code' in error && 'message' in error
}

export function createApiClient({
  baseUrl,
  getAccessToken,
  fetch,
}: CreateApiClientOptions): ApiClient {
  const client = createClient<paths>({
    baseUrl,
    // Resolve fetch lazily so test doubles (e.g. MSW) that patch globalThis.fetch later still apply.
    fetch: fetch ?? ((input) => globalThis.fetch(input)),
  })

  const middleware: Middleware = {
    async onRequest({ request }) {
      const token = await getAccessToken()
      if (token) request.headers.set('Authorization', `Bearer ${token}`)
      return request
    },
    async onResponse({ response }) {
      if (response.ok) return undefined
      let body: unknown = null
      try {
        body = await response.clone().json()
      } catch {
        // non-JSON error body: fall through to the generic error
      }
      if (isErrorBody(body)) {
        throw new ApiError(body.error.code, body.error.message, response.status)
      }
      throw new ApiError('http_error', response.statusText || 'Request failed', response.status)
    },
  }
  client.use(middleware)
  return client
}

/**
 * Unwraps the `{ data }` envelope from an openapi-fetch result. Errors are already thrown
 * by the middleware, so a missing `data` is a contract violation.
 */
export function unwrap<T>(result: { data?: { data: T } | undefined }): T {
  if (!result.data) throw new ApiError('empty_response', 'Response had no body', 500)
  return result.data.data
}
