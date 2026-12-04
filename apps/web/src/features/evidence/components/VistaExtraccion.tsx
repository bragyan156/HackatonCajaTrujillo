import { DOCUMENT_TYPE_LABELS, type ExtractedData, MOVEMENT_LABELS } from '../types'
import { formatMoney } from './money'

/** Read-only view of a document's data (confirmed, or seen by a read-only user). */
export function VistaExtraccion({ data }: { data: ExtractedData }) {
  return (
    <div className="space-y-4">
      <dl className="grid gap-4 text-dato sm:grid-cols-4">
        <div><dt className="text-meta text-gris">Tipo de documento</dt><dd className="mt-1 text-white">{DOCUMENT_TYPE_LABELS[data.document_type]}</dd></div>
        <div><dt className="text-meta text-gris">Fecha</dt><dd className="mt-1 text-white">{data.document_date ?? '-'}</dd></div>
        <div><dt className="text-meta text-gris">Ingresos</dt><dd className="numero mt-1 text-white">{formatMoney(data.income_total, data.currency)}</dd></div>
        <div><dt className="text-meta text-gris">Gastos</dt><dd className="numero mt-1 text-white">{formatMoney(data.expense_total, data.currency)}</dd></div>
      </dl>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[420px] text-left text-dato">
          <caption className="sr-only">Líneas</caption>
          <thead className="border-b border-divisor text-meta text-gris">
            <tr><th className="py-3 pr-4 font-medium">Descripción</th><th className="py-3 pr-4 font-medium">Fecha</th><th className="py-3 pr-4 font-medium">Tipo</th><th className="py-3 text-right font-medium">Monto</th></tr>
          </thead>
          <tbody>
            {data.entries.map((entry, index) => (
              // Lines have no id; in a read-only document their position is stable.
              <tr key={`${index}-${entry.description}`} className="border-b border-divisor">
                <td className="py-3 pr-4 text-white">{entry.description || '-'}</td>
                <td className="py-3 pr-4">{entry.entry_date ?? '-'}</td>
                <td className="py-3 pr-4">{MOVEMENT_LABELS[entry.movement]}</td>
                <td className="numero py-3 text-right">{formatMoney(entry.amount, data.currency)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
