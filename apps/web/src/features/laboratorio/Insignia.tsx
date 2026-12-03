import type { ReactNode } from 'react'

const TONOS = {
  neutro: 'border-divisor-alto text-tinta-2',
  activo: 'border-expuesto text-expuesto',
  exito: 'border-bajo text-bajo',
  error: 'border-critico text-critico',
} as const

export type TonoInsignia = keyof typeof TONOS

/** Small status chip. Colour never carries the meaning alone: the text always does. */
export function Insignia({ tono = 'neutro', children }: { tono?: TonoInsignia; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center rounded-control border px-2 py-0.5 text-meta font-medium ${TONOS[tono]}`}>
      {children}
    </span>
  )
}
