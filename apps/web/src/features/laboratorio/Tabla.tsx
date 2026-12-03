import type { ReactNode } from 'react'

/** Dark data table with a screen-reader caption, used by every ML list. */
export function Tabla({
  titulo,
  columnas,
  children,
}: {
  titulo: string
  columnas: string[]
  children: ReactNode
}) {
  return (
    <div className="overflow-x-auto rounded-superficie border border-divisor">
      <table aria-label={titulo} className="w-full min-w-[640px] text-left text-dato">
        <thead className="border-b border-divisor bg-superficie text-meta text-gris">
          <tr>
            {columnas.map((c, i) => (
              <th key={`${c}-${i}`} scope="col" className="px-4 py-4 font-medium">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  )
}

export function Fila({ seleccionada = false, children }: { seleccionada?: boolean; children: ReactNode }) {
  return (
    <tr
      aria-selected={seleccionada || undefined}
      className={`border-b border-divisor last:border-0 hover:bg-superficie ${seleccionada ? 'bg-superficie' : ''}`}
    >
      {children}
    </tr>
  )
}

export function Celda({ className = '', children }: { className?: string; children?: ReactNode }) {
  return <td className={`px-4 py-4 text-tinta-2 ${className}`}>{children}</td>
}
