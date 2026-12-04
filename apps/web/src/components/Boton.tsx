import type { ReactNode } from 'react'

const BASE =
  'inline-flex cursor-pointer items-center justify-center gap-2 rounded-control text-dato font-medium transition-colors duration-150 motion-reduce:transition-none disabled:cursor-not-allowed disabled:opacity-40'

const VARIANTES = {
  principal: 'bg-rojo-hondo text-white enabled:hover:bg-rojo-presionado enabled:active:bg-rojo-presionado',
  secundario: 'border border-divisor-alto text-tinta enabled:hover:bg-hover enabled:active:bg-superficie-alta',
  acento: 'bg-rojo-hondo text-white enabled:hover:bg-rojo-presionado enabled:active:bg-rojo-presionado',
  discreto: 'text-gris enabled:hover:text-tinta enabled:hover:bg-hover enabled:active:bg-superficie-alta',
} as const

const TAMANOS = {
  normal: 'min-h-11 px-5 py-2.5',
  compacto: 'min-h-11 px-3.5 py-2 lg:min-h-9 lg:py-1.5',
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
