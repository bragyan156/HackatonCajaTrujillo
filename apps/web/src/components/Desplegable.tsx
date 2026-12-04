import type { ReactNode } from 'react'
import { CaretDownIcon } from '@phosphor-icons/react'

/** Detalle opcional con teclado y estado abierto nativos del navegador. */
export function Desplegable({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <details className="group rounded-superficie border border-divisor bg-superficie/30">
      <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-4 rounded-superficie px-4 py-3 text-dato font-medium text-tinta-2 transition-colors hover:bg-superficie hover:text-tinta motion-reduce:transition-none [&::-webkit-details-marker]:hidden">
        {titulo}
        <CaretDownIcon size={18} className="shrink-0 transition-transform group-open:rotate-180 motion-reduce:transition-none" aria-hidden />
      </summary>
      <div className="border-t border-divisor p-4 sm:p-5">{children}</div>
    </details>
  )
}
