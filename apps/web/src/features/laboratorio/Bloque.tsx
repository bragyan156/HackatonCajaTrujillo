import type { ReactNode } from 'react'

/** Preformatted block (logs, JSON results, predictions). */
export function Bloque({ children, testId }: { children: ReactNode; testId?: string }) {
  return (
    <pre
      {...(testId ? { 'data-testid': testId } : {})}
      className="max-h-64 overflow-auto rounded-superficie border border-divisor bg-superficie p-4 text-meta text-tinta-2"
    >
      {children}
    </pre>
  )
}
