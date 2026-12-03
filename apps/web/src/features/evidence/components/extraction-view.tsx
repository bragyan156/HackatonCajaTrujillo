import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@repo/ui'
import { DOCUMENT_TYPE_LABELS, type ExtractedData, MOVEMENT_LABELS } from '../types'
import { formatMoney } from './money'

/** Read-only view of a document's data (used once it is confirmed). */
export function ExtractionView({ data }: { data: ExtractedData }) {
  return (
    <div className="space-y-3">
      <dl className="grid gap-2 text-sm sm:grid-cols-4">
        <div>
          <dt className="text-muted-foreground">Document type</dt>
          <dd>{DOCUMENT_TYPE_LABELS[data.document_type]}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Date</dt>
          <dd>{data.document_date ?? '-'}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Income</dt>
          <dd>{formatMoney(data.income_total, data.currency)}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Expense</dt>
          <dd>{formatMoney(data.expense_total, data.currency)}</dd>
        </div>
      </dl>
      <Table aria-label="Lines">
        <TableHeader>
          <TableRow>
            <TableHead>Description</TableHead>
            <TableHead>Date</TableHead>
            <TableHead>Type</TableHead>
            <TableHead className="text-right">Amount</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.entries.map((entry, index) => (
            // Lines have no id; in a confirmed (read-only) document their position is stable.
            <TableRow key={`${index}-${entry.description}`}>
              <TableCell>{entry.description || '-'}</TableCell>
              <TableCell>{entry.entry_date ?? '-'}</TableCell>
              <TableCell>{MOVEMENT_LABELS[entry.movement]}</TableCell>
              <TableCell className="text-right tabular-nums">
                {formatMoney(entry.amount, data.currency)}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
