import type { Session } from '@supabase/supabase-js'

export type { Session }

export interface AuthContextValue {
  session: Session | null
  /** True until the initial session has been read from Supabase. */
  loading: boolean
  signIn: (email: string, password: string) => Promise<void>
  signOut: () => Promise<void>
}
