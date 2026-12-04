import { formatearSoles } from '@/lib/formato'
import type { ClienteCartera } from '@/lib/api/types'

export function ResumenClientesAsesor({ clientes }: { clientes: ClienteCartera[] }) {
  const totalSaldo = clientes.reduce((s, c) => s + c.saldoCapital, 0)

  return (
    <dl className="mb-8 grid grid-cols-2 gap-3 border-b border-divisor pb-6 sm:max-w-none">
      {[
        ['Clientes asignados', clientes.length],
        ['Saldo asignado', formatearSoles(totalSaldo)],
      ].map(([etiqueta, valor]) => (
        <div key={etiqueta} className="text-center">
          <dt className="flex min-h-9 items-start text-meta text-gris">{etiqueta}</dt>
          <dd className="numero mt-2 text-subtitulo sm:text-seccion">{valor}</dd>
        </div>
      ))}
    </dl>
  )
}
