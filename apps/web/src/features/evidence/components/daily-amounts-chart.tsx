import { useState } from 'react'
import type { EvidenceSummary } from '../types'
import { formatMoney } from './money'

type Day = EvidenceSummary['by_date'][number]

interface Props {
  days: Day[]
  currency: string
}

const SERIES = [
  { key: 'income', label: 'Income', color: 'var(--series-income)' },
  { key: 'expense', label: 'Expense', color: 'var(--series-expense)' },
] as const

/** Readable tick labels: at most ~8 dates under the axis. */
function tickEvery(count: number): number {
  return Math.max(1, Math.ceil(count / 8))
}

function shortDay(day: string): string {
  const [, month, date] = day.split('-')
  return `${date}/${month}`
}

/**
 * Income and expense per day, as grouped bars on one axis. Hover or focus a day for its
 * values; the table under the chart carries the same numbers.
 */
export function DailyAmountsChart({ days, currency }: Props) {
  const [active, setActive] = useState<string | null>(null)
  if (days.length === 0) {
    return <p className="text-sm text-muted-foreground">No dated lines confirmed yet.</p>
  }
  const max = Math.max(...days.map((d) => Math.max(d.income, d.expense)), 1)
  const every = tickEvery(days.length)
  return (
    <figure className="evidence-viz space-y-3" aria-label="Income and expense per day">
      <div className="flex items-center gap-4 text-sm text-muted-foreground" role="list">
        {SERIES.map((s) => (
          <span key={s.key} className="flex items-center gap-1.5" role="listitem">
            <span className="size-2.5 rounded-sm" style={{ background: s.color }} aria-hidden />
            {s.label}
          </span>
        ))}
      </div>
      <div className="grid grid-cols-[auto_1fr] gap-x-2 gap-y-1">
        <div className="flex h-48 flex-col justify-between text-xs text-muted-foreground tabular-nums">
          <span>{formatMoney(max, currency)}</span>
          <span>{formatMoney(0, currency)}</span>
        </div>
        <div className="relative flex h-48 flex-1 items-end gap-1 border-b border-border">
          <div
            className="pointer-events-none absolute inset-x-0 top-0 border-t border-dashed border-border"
            aria-hidden
          />
          {days.map((d) => (
            <div
              key={d.day}
              tabIndex={0}
              role="img"
              aria-label={`${d.day}: income ${formatMoney(d.income, currency)}, expense ${formatMoney(d.expense, currency)}`}
              className="relative flex h-full min-w-2 flex-1 items-end justify-center gap-[2px] rounded-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
              onMouseEnter={() => setActive(d.day)}
              onMouseLeave={() => setActive(null)}
              onFocus={() => setActive(d.day)}
              onBlur={() => setActive(null)}
            >
              {SERIES.map((s) => (
                <span
                  key={s.key}
                  className="block max-w-6 flex-1 rounded-t-[4px]"
                  style={{
                    height: `${(d[s.key] / max) * 100}%`,
                    background: s.color,
                    opacity: active && active !== d.day ? 0.45 : 1,
                  }}
                />
              ))}
              {active === d.day ? (
                <div
                  role="tooltip"
                  className="absolute bottom-full z-10 mb-2 w-max rounded-md border bg-popover px-3 py-2 text-xs text-popover-foreground shadow-md"
                >
                  <p className="font-medium">{d.day}</p>
                  {SERIES.map((s) => (
                    <p key={s.key} className="flex items-center gap-1.5 tabular-nums">
                      <span
                        className="size-2 rounded-sm"
                        style={{ background: s.color }}
                        aria-hidden
                      />
                      {s.label}: {formatMoney(d[s.key], currency)}
                    </p>
                  ))}
                </div>
              ) : null}
            </div>
          ))}
        </div>
        <div aria-hidden />
        <div className="flex gap-1 text-xs text-muted-foreground" aria-hidden>
          {days.map((d, index) => (
            <span key={d.day} className="min-w-2 flex-1 text-center">
              {index % every === 0 ? shortDay(d.day) : ''}
            </span>
          ))}
        </div>
      </div>
    </figure>
  )
}
