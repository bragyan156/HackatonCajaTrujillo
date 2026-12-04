import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Boton } from '@/components/Boton'
import { useSesion } from '@/app/sesion'

export function Login() {
  const { user, signIn, cargandoAuth } = useSesion()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  if (!cargandoAuth && user) {
    return <Navigate to="/dashboard" replace />
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setEnviando(true)
    try {
      await signIn(email.trim(), password)
      navigate('/dashboard', { replace: true })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No pudimos iniciar sesión')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-fondo px-4">
      <div className="w-full max-w-sm rounded-superficie border border-divisor bg-superficie p-7">
        <p className="etiqueta text-rojo">CAUCE · Caja Trujillo</p>
        <h1 className="mt-2 font-titulo text-titulo font-bold text-white">Iniciar sesión</h1>
        <p className="mt-2 text-dato text-tinta-2">
          Ingresa con tu cuenta de Supabase para acceder a la cartera y evaluaciones.
        </p>

        <form onSubmit={onSubmit} className="mt-6 space-y-4">
          <label className="block text-dato text-tinta-2">
            Correo electrónico
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="asesor@cajatrujillo.pe"
              className="mt-2 min-h-11 w-full rounded-control border border-divisor bg-fondo px-3 text-dato text-white"
            />
          </label>

          <label className="block text-dato text-tinta-2">
            Contraseña
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="mt-2 min-h-11 w-full rounded-control border border-divisor bg-fondo px-3 text-dato text-white"
            />
          </label>

          {error ? <p className="text-dato text-rojo">{error}</p> : null}

          <Boton variante="principal" type="submit" disabled={enviando} className="w-full justify-center">
            {enviando ? 'Ingresando…' : 'Ingresar'}
          </Boton>
        </form>
      </div>
    </div>
  )
}
