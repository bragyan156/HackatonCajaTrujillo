import { createClient } from '@supabase/supabase-js'
import { env } from './env'

/** Supabase is used for Auth ONLY. All data and file access goes through the FastAPI backend. */
export const supabase = createClient(env.supabaseUrl, env.supabaseAnonKey)
