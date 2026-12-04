import { zodResolver } from '@hookform/resolvers/zod'
import { EyeIcon, EyeSlashIcon, CircleNotchIcon, WarningCircleIcon } from '@phosphor-icons/react'
import { useId, useState } from 'react'
import { useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import { loginSchema, type LoginValues } from '../schemas/login-schema'

interface Props {
  onSubmit: (values: LoginValues) => Promise<unknown>
  error?: string | undefined
}

export function FormularioLogin({ onSubmit, error }: Props) {
  const id = useId()
  const [mostrarClave, setMostrarClave] = useState(false)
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
      <div>
        <label htmlFor={`${id}-correo`} className="block text-dato font-medium text-tinta-2">Correo</label>
        <input
          id={`${id}-correo`}
          type="email"
          autoComplete="email"
          autoCapitalize="none"
          spellCheck={false}
          required
          className="campo mt-2"
          aria-invalid={errors.email ? true : undefined}
          aria-describedby={errors.email ? `${id}-correo-error` : undefined}
          {...register('email')}
        />
        {errors.email ? <p id={`${id}-correo-error`} className="mt-2 text-meta text-critico">{errors.email.message}</p> : null}
      </div>
      <div>
        <label htmlFor={`${id}-clave`} className="block text-dato font-medium text-tinta-2">Contraseña</label>
        <div className="relative mt-2">
          <input
            id={`${id}-clave`}
            type={mostrarClave ? 'text' : 'password'}
            autoComplete="current-password"
            required
            className="campo pr-14"
            aria-invalid={errors.password ? true : undefined}
            aria-describedby={errors.password ? `${id}-clave-error` : undefined}
            {...register('password')}
          />
          <button
            type="button"
            aria-label={mostrarClave ? 'Ocultar contraseña' : 'Mostrar contraseña'}
            aria-pressed={mostrarClave}
            aria-controls={`${id}-clave`}
            onClick={() => setMostrarClave((actual) => !actual)}
            className="absolute inset-y-0 right-0 flex min-h-11 w-12 cursor-pointer items-center justify-center rounded-r-control text-gris transition-colors hover:bg-hover hover:text-white motion-reduce:transition-none"
          >
            {mostrarClave ? <EyeSlashIcon size={20} aria-hidden /> : <EyeIcon size={20} aria-hidden />}
          </button>
        </div>
        {errors.password ? (
          <p id={`${id}-clave-error`} className="mt-2 text-meta text-critico">{errors.password.message}</p>
        ) : null}
      </div>
      {error ? (
        <p role="alert" className="flex items-start gap-2 rounded-control border border-critico/40 bg-critico/5 p-3 text-dato text-critico">
          <WarningCircleIcon className="mt-0.5 size-5 shrink-0" aria-hidden />
          <span>{error}</span>
        </p>
      ) : null}
      <Boton type="submit" variante="principal" className="w-full" disabled={isSubmitting} aria-busy={isSubmitting}>
        {isSubmitting ? <CircleNotchIcon className="size-5 motion-safe:animate-spin" aria-hidden /> : null}
        {isSubmitting ? 'Iniciando sesión' : 'Iniciar sesión'}
      </Boton>
    </form>
  )
}
