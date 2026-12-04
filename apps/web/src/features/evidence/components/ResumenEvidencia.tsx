import type { ReactNode } from 'react'
import { Cifra } from '@/components/Cifra'
import { Seccion } from '@/components/Seccion'
import { Desplegable } from '@/components/Desplegable'
import { useEvidenceSummary } from '../hooks/use-evidence'
import { DOCUMENT_TYPE_LABELS, type EvidenceSummary } from '../types'
import { formatMoney } from './money'

const TH = 'py-3 pr-4 font-medium'

/** Figures of the confirmed documents: income, expense, net, counts, per day and per type. */
export function CifrasEvidencia({ summary, detalle = false }: { summary: EvidenceSummary; detalle?: boolean }) {
  const currency = summary.currencies[0] ?? 'PEN'
  const money = (v: number) => formatMoney(v, currency)
  return (
    <div className="space-y-8">
      {summary.currencies.length > 1 ? (
        <p role="alert" className="text-dato text-critico">Los documentos confirmados mezclan monedas ({summary.currencies.join(', ')}); los totales las suman como si fueran {currency}.</p>
      ) : null}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-superficie border border-divisor bg-superficie p-5">
          <Cifra etiqueta="Ingresos confirmados" valor={money(summary.income_total)} />
        </div>
        <div className="rounded-superficie border border-divisor bg-superficie p-5">
          <Cifra etiqueta="Gastos confirmados" valor={money(summary.expense_total)} />
        </div>
        <div className="rounded-superficie border border-divisor bg-superficie p-5">
          <Cifra etiqueta="Neto" valor={money(summary.net)} nota="Ingresos menos gastos" />
        </div>
      </div>
      <div className="grid gap-5 border-b border-divisor pb-6 sm:grid-cols-2">
        <Cifra etiqueta="Documentos confirmados" valor={summary.confirmed_documents} nota={`${summary.photos} fotos registradas`} />
        <Cifra etiqueta="Pendientes de revisión" valor={summary.pending_review} acento={summary.pending_review > 0} />
      </div>
      {detalle ? (
        <Desplegable titulo="Ver desglose de documentos">
          <div className="space-y-8">
            <div className="overflow-x-auto">
              <h3 className="mb-3 text-dato font-semibold text-tinta">Por día</h3>
              {summary.by_date.length === 0 ? <p className="text-dato text-gris">Aún no hay líneas con fecha confirmadas.</p> : (
                <table className="w-full min-w-[420px] text-left text-dato">
                  <caption className="sr-only">Importes por día</caption>
                  <thead className="border-b border-divisor text-meta text-gris"><tr><th scope="col" className={TH}>Fecha</th><th scope="col" className={`${TH} text-right`}>Ingresos</th><th scope="col" className={`${TH} text-right`}>Gastos</th></tr></thead>
                  <tbody>{summary.by_date.map((d) => <tr key={d.day} className="border-b border-divisor"><td className="py-3 pr-4 text-white">{d.day}</td><td className="numero py-3 pr-4 text-right">{money(d.income)}</td><td className="numero py-3 pr-4 text-right">{money(d.expense)}</td></tr>)}</tbody>
                </table>
              )}
            </div>
            <div className="overflow-x-auto">
              <h3 className="mb-3 text-dato font-semibold text-tinta">Por tipo de documento</h3>
              {summary.by_document_type.length === 0 ? <p className="text-dato text-gris">Aún no hay documentos confirmados.</p> : (
                <table className="w-full min-w-[480px] text-left text-dato">
                  <caption className="sr-only">Importes por tipo de documento</caption>
                  <thead className="border-b border-divisor text-meta text-gris"><tr><th scope="col" className={TH}>Tipo de documento</th><th scope="col" className={`${TH} text-right`}>Documentos</th><th scope="col" className={`${TH} text-right`}>Ingresos</th><th scope="col" className={`${TH} text-right`}>Gastos</th></tr></thead>
                  <tbody>{summary.by_document_type.map((t) => <tr key={t.document_type} className="border-b border-divisor"><td className="py-3 pr-4 text-white">{DOCUMENT_TYPE_LABELS[t.document_type]}</td><td className="numero py-3 pr-4 text-right">{t.document_count}</td><td className="numero py-3 pr-4 text-right">{money(t.income)}</td><td className="numero py-3 pr-4 text-right">{money(t.expense)}</td></tr>)}</tbody>
                </table>
              )}
            </div>
          </div>
        </Desplegable>
      ) : null}
    </div>
  )
}

/** Summary section backed by the API; without `clientCode` it covers the whole zone. */
export function ResumenEvidencia({ clientCode, titulo, descripcion, acciones, detalle = false }: {
  clientCode?: string
  titulo: string
  descripcion: string
  acciones?: ReactNode
  detalle?: boolean
}) {
  const resumen = useEvidenceSummary(clientCode)
  return (
    <Seccion titulo={titulo} descripcion={descripcion} acciones={acciones}>
      {resumen.isError ? <p role="alert" className="text-dato text-critico">No pudimos cargar el resumen de evidencia.</p> : null}
      {resumen.data ? <CifrasEvidencia summary={resumen.data} detalle={detalle} /> : resumen.isError ? null : <p className="text-dato text-gris">Cargando resumen…</p>}
    </Seccion>
  )
}
