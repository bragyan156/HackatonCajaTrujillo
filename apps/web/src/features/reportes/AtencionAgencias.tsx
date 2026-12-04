import { Link } from 'react-router'
import { ArrowUpRightIcon } from '@phosphor-icons/react'
import { Seccion } from '@/components/Seccion'
import { Desplegable } from '@/components/Desplegable'
import { formatearPorcentaje, formatearSoles } from '@/lib/formato'

export interface AtencionAgencia {
  nombre: string
  clientes: number
  atendidos: number
  saldo: number
}

export function AtencionAgencias({ agencias }: { agencias: AtencionAgencia[] }) {
  return (
    <Seccion titulo="Atención por agencia">
      <div className="mb-5 flex flex-wrap gap-5 text-meta text-gris">
        <span className="flex items-center gap-2"><span className="size-2.5 rounded-sm bg-bajo" aria-hidden />Con gestión</span>
        <span className="flex items-center gap-2"><span className="size-2.5 rounded-sm bg-divisor" aria-hidden />Sin gestión</span>
      </div>
      <ul className="mb-6 grid gap-4 md:grid-cols-2">
        {agencias.map((a) => {
          const proporcion = a.clientes ? a.atendidos / a.clientes : 0
          return (
            <li key={a.nombre} className="min-w-0 rounded-superficie border border-divisor bg-superficie p-5">
              <div className="flex items-start justify-between gap-4">
                <Link to={`/cartera?agencia=${encodeURIComponent(a.nombre)}`} className="inline-flex min-h-11 items-center gap-2 text-dato font-medium text-tinta hover:underline">
                  {a.nombre}<ArrowUpRightIcon size={16} className="shrink-0 text-gris" aria-hidden />
                </Link>
                <span className="numero pt-2 text-seccion text-tinta">{formatearPorcentaje(proporcion)}</span>
              </div>
              <div
                role="meter"
                aria-label={`Cobertura de ${a.nombre}`}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={Number((proporcion * 100).toFixed(1))}
                aria-valuetext={`${a.atendidos} de ${a.clientes} clientes con gestión`}
                className="mt-3 h-2 overflow-hidden rounded-full bg-divisor"
              >
                <div className="h-full rounded-full bg-bajo" style={{ width: `${proporcion * 100}%` }} />
              </div>
              <div className="mt-3 flex flex-wrap justify-between gap-2 text-meta text-gris">
                <span>{a.atendidos} de {a.clientes} clientes con gestión</span>
                <span className="cifra">{formatearSoles(a.saldo)}</span>
              </div>
            </li>
          )
        })}
      </ul>
      {agencias.length === 0 ? <p className="mb-5 text-dato text-gris">Sin agencias en la cartera actual.</p> : null}
      <Desplegable titulo="Ver tabla de agencias">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-left text-dato">
            <caption className="sr-only">Atención por agencia</caption>
            <thead className="border-b border-divisor text-meta text-gris">
              <tr>{['Agencia', 'Clientes', 'Con gestión', 'Cobertura', 'Saldo'].map((h) => <th key={h} scope="col" className="px-3 py-3 font-medium">{h}</th>)}</tr>
            </thead>
            <tbody>
              {agencias.map((a) => (
                <tr key={a.nombre} className="border-b border-divisor last:border-0">
                  <th scope="row" className="px-3 py-4 font-medium text-tinta">{a.nombre}</th>
                  <td className="cifra px-3 py-4">{a.clientes}</td>
                  <td className="cifra px-3 py-4">{a.atendidos}</td>
                  <td className="cifra px-3 py-4">{formatearPorcentaje(a.clientes ? a.atendidos / a.clientes : 0)}</td>
                  <td className="cifra px-3 py-4">{formatearSoles(a.saldo)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Desplegable>
    </Seccion>
  )
}
