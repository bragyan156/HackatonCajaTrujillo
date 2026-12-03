import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, AlertDescription, Button, Input, Label } from '@repo/ui'
import { useForm } from 'react-hook-form'
import { loginSchema, type LoginValues } from '../schemas/login-schema'

interface Props {
  onSubmit: (values: LoginValues) => Promise<unknown>
  error?: string | undefined
}

export function LoginForm({ onSubmit, error }: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) })
  return (
    <form
      className="space-y-4"
      noValidate
      onSubmit={handleSubmit(async (values) => void (await onSubmit(values)))}
    >
      <div className="space-y-1.5">
        <Label htmlFor="login-email">Email</Label>
        <Input id="login-email" type="email" autoComplete="email" {...register('email')} />
        {errors.email ? <p className="text-sm text-destructive">{errors.email.message}</p> : null}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="login-password">Password</Label>
        <Input
          id="login-password"
          type="password"
          autoComplete="current-password"
          {...register('password')}
        />
        {errors.password ? (
          <p className="text-sm text-destructive">{errors.password.message}</p>
        ) : null}
      </div>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      <Button className="w-full" type="submit" disabled={isSubmitting}>
        Sign in
      </Button>
    </form>
  )
}
