import { supabase } from '@/lib/supabase'

const API_BASE = ((import.meta.env.VITE_API_URL as string | undefined) || 'http://localhost:8000').replace(
  /\/$/,
  '',
)

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const { data: sessionData } = await supabase.auth.getSession()
  const token = sessionData.session?.access_token
  const headers = new Headers(init.headers)
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers })
  const json = (await res.json().catch(() => null)) as
    | { data?: T; error?: { code?: string; message?: string } }
    | null

  if (!res.ok) {
    const msg = json?.error?.message || `Error HTTP ${res.status}`
    throw new Error(msg)
  }
  if (!json || json.data === undefined) {
    throw new Error('Respuesta inesperada del servidor')
  }
  return json.data
}
