import { CaretDownIcon as ChevronDown, SignOutIcon, UserCircleIcon } from '@phosphor-icons/react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useSesion, type Rol } from '@/app/sesion'
import { useAuth } from '@/features/auth/hooks/auth-context'

const ETIQUETA_ROL: Record<Rol, string> = {
  admin: 'Administrador',
  analyst: 'Analista',
  viewer: 'Solo lectura',
}

/** Real signed-in user: email, role and the sign-out action. */
export function MenuUsuario() {
  const { email, rol, soloLectura } = useSesion()
  const { signOut } = useAuth()
  const navigate = useNavigate()
  const [abierto, setAbierto] = useState(false)

  async function salir() {
    await signOut()
    await navigate('/login', { replace: true })
  }

  return (
    <div className="relative flex items-center">
      {soloLectura ? <span className="etiqueta hidden px-2 text-expuesto sm:inline">{ETIQUETA_ROL.viewer}</span> : null}
      <button
        type="button"
        aria-expanded={abierto}
        aria-label={email}
        onClick={() => setAbierto((v) => !v)}
        className="etiqueta flex items-center gap-2 py-2.5 pl-3 pr-2 text-tinta transition-colors hover:bg-hover"
      >
        {/* On narrow screens the email would push the header past the viewport. */}
        <UserCircleIcon className="size-5 sm:hidden" aria-hidden />
        <span className="hidden max-w-40 truncate sm:inline">{email}</span>
        <ChevronDown className="size-3.5 text-gris" aria-hidden />
      </button>
      {abierto ? (
        <div className="absolute right-0 top-full z-20 mt-1 w-64 border border-divisor bg-superficie-alta p-4">
          <p className="truncate text-dato text-tinta">{email}</p>
          <p className="etiqueta mt-1 text-gris">
            Rol: {(ETIQUETA_ROL as Partial<Record<string, string>>)[rol] ?? ETIQUETA_ROL.viewer}
          </p>
          <button
            type="button"
            onClick={() => void salir()}
            className="etiqueta mt-4 flex w-full items-center gap-2 border border-divisor-alto px-3 py-2.5 text-tinta hover:bg-hover"
          >
            <SignOutIcon className="size-4" aria-hidden />
            Cerrar sesión
          </button>
        </div>
      ) : null}
    </div>
  )
}
