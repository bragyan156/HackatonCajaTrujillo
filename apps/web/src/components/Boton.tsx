import type { ReactNode } from 'react'

const BASE =
  'inline-flex items-center justify-center gap-2 rounded-control text-dato font-medium transition-colors disabled:opacity-40 disabled:pointer-events-none'

const VARIANTES = {
  principal: 'bg-rojo-hondo text-white hover:bg-[#9e1509]',
  secundario: 'border border-divisor-alto text-tinta hover:bg-hover',
  acento: 'bg-rojo-hondo text-white hover:bg-rojo',
  discreto: 'text-gris hover:text-tinta hover:bg-hover',
} as const

const TAMANOS = {
  normal: 'h-11 px-5',
  compacto: 'h-9 px-3.5',
} as const

interface Props extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variante?: keyof typeof VARIANTES
  tamano?: keyof typeof TAMANOS
  children: ReactNode
}

export function Boton({
  variante = 'secundario',
  tamano = 'normal',
  className = '',
  children,
  ...props
}: Props) {
  return (
    <button className={`${BASE} ${VARIANTES[variante]} ${TAMANOS[tamano]} ${className}`} {...props}>
      {children}
    </button>
  )
}
