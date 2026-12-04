/** The only environment variables the browser reads (vite `envDir` = repository root). */
export const env = {
  apiUrl: (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000',
  supabaseUrl:
    (import.meta.env.VITE_SUPABASE_URL as string | undefined) ?? 'http://127.0.0.1:54321',
  supabaseAnonKey:
    (import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined) ?? 'missing-anon-key',
  /** Only tests may fall back to the bundled sample portfolio; the app shows an error instead. */
  datosDeEjemplo: import.meta.env.MODE === 'test',
}
