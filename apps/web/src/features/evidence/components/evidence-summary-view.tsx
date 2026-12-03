import {
  Alert,
  AlertDescription,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@repo/ui'
import { DOCUMENT_TYPE_LABELS, type EvidenceSummary } from '../types'
import { DailyAmountsChart } from './daily-amounts-chart'
import { formatMoney } from './money'

function StatTile({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <Card>
      <CardContent className="space-y-1 pt-6">
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="text-2xl font-semibold tabular-nums">{value}</p>
        {note ? <p className="text-xs text-muted-foreground">{note}</p> : null}
      </CardContent>
    </Card>
  )
}

/** The manager's view: figures from the confirmed documents only. */
export function EvidenceSummaryView({ summary }: { summary: EvidenceSummary }) {
  const currency = summary.currencies[0] ?? 'PEN'
  const money = (value: number) => formatMoney(value, currency)
  return (
    <div className="space-y-6">
      {summary.currencies.length > 1 ? (
        <Alert variant="destructive">
          <AlertDescription>
            The confirmed documents mix currencies ({summary.currencies.join(', ')}); the totals add
            them as if they were {currency}.
          </AlertDescription>
        </Alert>
      ) : null}
      <section aria-label="Key figures" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile label="Income" value={money(summary.income_total)} />
        <StatTile label="Expense" value={money(summary.expense_total)} />
        <StatTile label="Net" value={money(summary.net)} note="Income minus expense" />
        <StatTile
          label="Confirmed documents"
          value={String(summary.confirmed_documents)}
          note={`${summary.pending_review} pending review · ${summary.photos} photos`}
        />
      </section>
      <Card>
        <CardHeader>
          <CardTitle>Income and expense per day</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <DailyAmountsChart days={summary.by_date} currency={currency} />
          {summary.by_date.length > 0 ? (
            <details>
              <summary className="cursor-pointer text-sm text-muted-foreground">
                Show as a table
              </summary>
              <Table aria-label="Amounts per day">
                <TableHeader>
                  <TableRow>
                    <TableHead>Date</TableHead>
                    <TableHead className="text-right">Income</TableHead>
                    <TableHead className="text-right">Expense</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {summary.by_date.map((d) => (
                    <TableRow key={d.day}>
                      <TableCell>{d.day}</TableCell>
                      <TableCell className="text-right tabular-nums">{money(d.income)}</TableCell>
                      <TableCell className="text-right tabular-nums">{money(d.expense)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </details>
          ) : null}
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>By document type</CardTitle>
        </CardHeader>
        <CardContent>
          {summary.by_document_type.length === 0 ? (
            <p className="text-sm text-muted-foreground">No confirmed documents yet.</p>
          ) : (
            <Table aria-label="Amounts by document type">
              <TableHeader>
                <TableRow>
                  <TableHead>Document type</TableHead>
                  <TableHead className="text-right">Documents</TableHead>
                  <TableHead className="text-right">Income</TableHead>
                  <TableHead className="text-right">Expense</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {summary.by_document_type.map((t) => (
                  <TableRow key={t.document_type}>
                    <TableCell>{DOCUMENT_TYPE_LABELS[t.document_type]}</TableCell>
                    <TableCell className="text-right tabular-nums">{t.document_count}</TableCell>
                    <TableCell className="text-right tabular-nums">{money(t.income)}</TableCell>
                    <TableCell className="text-right tabular-nums">{money(t.expense)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
