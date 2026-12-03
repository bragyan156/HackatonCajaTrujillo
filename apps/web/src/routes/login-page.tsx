import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@repo/ui'
import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router'
import { LoginForm } from '@/features/auth/components/login-form'
import { useAuth } from '@/features/auth/hooks/auth-context'
import { errorMessage } from '@/lib/errors'

export function LoginPage() {
  const { session, signIn } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState<string>()
  if (session) return <Navigate to="/" replace />
  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>Sign in</CardTitle>
          <CardDescription>Use your CajaTrujillo account.</CardDescription>
        </CardHeader>
        <CardContent>
          <LoginForm
            error={error}
            onSubmit={async ({ email, password }) => {
              try {
                setError(undefined)
                await signIn(email, password)
                await navigate('/')
              } catch (e) {
                setError(errorMessage(e))
              }
            }}
          />
        </CardContent>
      </Card>
    </div>
  )
}
