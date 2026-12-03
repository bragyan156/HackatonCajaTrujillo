import { useEffect, useMemo, useState, type ReactNode } from 'react'
import {
  getSession,
  onSessionChange,
  signInWithPassword,
  signOut,
} from '@/features/auth/api/auth-api'
import { AuthContext } from '@/features/auth/hooks/auth-context'
import type { AuthContextValue, Session } from '@/features/auth/types'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    getSession()
      .then((current) => {
        if (active) setSession(current)
      })
      .catch(() => undefined)
      .finally(() => {
        if (active) setLoading(false)
      })
    const unsubscribe = onSessionChange((next) => {
      setSession(next)
      setLoading(false)
    })
    return () => {
      active = false
      unsubscribe()
    }
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({ session, loading, signIn: signInWithPassword, signOut }),
    [session, loading],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
