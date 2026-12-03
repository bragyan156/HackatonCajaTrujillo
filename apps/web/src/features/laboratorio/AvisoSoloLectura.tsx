import { LockSimpleIcon } from '@phosphor-icons/react'
import { MENSAJE_SOLO_LECTURA } from './etiquetas'

/** Replaces a write form for the read-only `viewer` profile. */
export function AvisoSoloLectura() {
  return (
    <p className="flex items-center gap-3 rounded-superficie border border-divisor bg-superficie px-4 py-3 text-dato text-tinta-2">
      <LockSimpleIcon className="size-4 shrink-0 text-gris" aria-hidden />
      {MENSAJE_SOLO_LECTURA}
    </p>
  )
}
