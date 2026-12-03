import type { ReactNode } from 'react'

/** Label + control + inline validation error, in the prototype's form style. */
export function Campo({
  id,
  etiqueta,
  error,
  children,
}: {
  id: string
  etiqueta: string
  error?: string | undefined
  children: ReactNode
}) {
  return (
    <div>
      <label htmlFor={id} className="mb-2 block text-meta text-tinta-2">
        {etiqueta}
      </label>
      {children}
      {error ? <p className="mt-1.5 text-meta text-critico">{error}</p> : null}
    </div>
  )
}

/** Native select styled as a `campo`; keeps react-hook-form `register` and keyboard behaviour. */
export function SelectorNativo({
  className = '',
  children,
  ...props
}: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={`campo ${className}`} {...props}>
      {children}
    </select>
  )
}
