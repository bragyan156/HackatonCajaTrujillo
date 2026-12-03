import { createApiClient } from '@repo/api-client'
import { env } from './env'
import { supabase } from './supabase'

export const api = createApiClient({
  baseUrl: env.apiUrl,
  getAccessToken: async () => (await supabase.auth.getSession()).data.session?.access_token,
})
