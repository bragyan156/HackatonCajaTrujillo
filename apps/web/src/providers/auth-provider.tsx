import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import {
  getSession,
  onSessionChange,
  signInWithPassword,
  signOut,
} from '@/features/auth/api/auth-api'
import { AuthContext } from '@/features/auth/hooks/auth-context'
import type { AuthContextValue, Session } from '@/features/auth/types'
import { clearLocalData } from '@/lib/local-data'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [loading, setLoading] = useState(true)
  const queryClient = useQueryClient()
  // Id of the user whose data is cached; undefined until the first session is known.
  const userId = useRef<string | null | undefined>(undefined)

  useEffect(() => {
    let active = true
    // When the user changes (sign-out, or another account), drop everything cached for the
    // previous one: server data in React Query and CAUCE data in localStorage.
    const track = (next: Session | null) => {
      const nextId = next?.user.id ?? null
      if (userId.current !== undefined && userId.current !== nextId) {
        queryClient.clear()
        clearLocalData()
      }
      userId.current = nextId
    }
    getSession()
      .then((current) => {
        if (!active) return
        track(current)
        setSession(current)
      })
      .catch(() => undefined)
      .finally(() => {
        if (active) setLoading(false)
      })
    const unsubscribe = onSessionChange((next) => {
      track(next)
      setSession(next)
      setLoading(false)
    })
    return () => {
      active = false
      unsubscribe()
    }
  }, [queryClient])

  const value = useMemo<AuthContextValue>(
    () => ({ session, loading, signIn: signInWithPassword, signOut }),
    [session, loading],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
