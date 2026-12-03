import { Link } from 'react-router-dom'
import { CaretRightIcon } from '@phosphor-icons/react'
import type { ClienteCartera } from '@/lib/api/types'
import { Semaforo } from './Semaforo'
import { formatearSoles } from '@/lib/formato'

export function ClienteMini({ cliente }: { cliente: ClienteCartera }) {
  return (
    <Link to={`/cartera/${cliente.clienteId}`} className="flex h-full flex-col rounded-superficie border border-divisor bg-superficie p-5 hover:bg-hover">
      <span className="flex items-start justify-between gap-3"><span className="text-dato font-medium text-white">{cliente.negocio}</span><CaretRightIcon className="size-4 shrink-0 text-gris" aria-hidden /></span>
      <span className="mt-2 text-meta text-tinta-2">{cliente.distrito} · {cliente.agencia}</span>
      <span className="mt-5"><Semaforo nivel={cliente.nivelRiesgo} /></span>
      <span className="cifra mt-3 text-subtitulo text-white">{formatearSoles(cliente.saldoCapital)}</span>
    </Link>
  )
}
