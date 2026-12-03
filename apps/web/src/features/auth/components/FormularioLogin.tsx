import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import { loginSchema, type LoginValues } from '../schemas/login-schema'

interface Props {
  onSubmit: (values: LoginValues) => Promise<unknown>
  error?: string | undefined
}

export function FormularioLogin({ onSubmit, error }: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) })
  return (
    <form
      className="space-y-5"
      noValidate
      onSubmit={handleSubmit(async (values) => void (await onSubmit(values)))}
    >
      <label className="block text-meta text-tinta-2">
        Correo
        <input
          type="email"
          autoComplete="email"
          className="campo mt-2"
          aria-invalid={errors.email ? true : undefined}
          {...register('email')}
        />
        {errors.email ? <span className="mt-1.5 block text-meta text-critico">{errors.email.message}</span> : null}
      </label>
      <label className="block text-meta text-tinta-2">
        Contraseña
        <input
          type="password"
          autoComplete="current-password"
          className="campo mt-2"
          aria-invalid={errors.password ? true : undefined}
          {...register('password')}
        />
        {errors.password ? (
          <span className="mt-1.5 block text-meta text-critico">{errors.password.message}</span>
        ) : null}
      </label>
      {error ? (
        <p role="alert" className="border border-critico px-3 py-2 text-dato text-critico">
          {error}
        </p>
      ) : null}
      <Boton type="submit" variante="principal" className="w-full" disabled={isSubmitting}>
        Iniciar sesión
      </Boton>
    </form>
  )
}
