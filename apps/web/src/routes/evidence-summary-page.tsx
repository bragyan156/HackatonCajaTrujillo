import { Input, Label } from '@repo/ui'
import { useState } from 'react'
import { EvidenceSummaryView } from '@/features/evidence/components/evidence-summary-view'
import { useEvidenceSummary } from '@/features/evidence/hooks/use-evidence'
import { PageHeader, QueryState } from './page-header'

export function EvidenceSummaryPage() {
  const [client, setClient] = useState('')
  const summary = useEvidenceSummary(client.trim())
  return (
    <>
      <PageHeader
        title="Evidence summary"
        description="Figures from the documents advisors confirmed. Documents still in review are not counted."
      />
      <div className="max-w-xs space-y-1.5">
        <Label htmlFor="summary-client">Client code (empty for all clients)</Label>
        <Input
          id="summary-client"
          value={client}
          onChange={(event) => setClient(event.target.value)}
        />
      </div>
      <QueryState isPending={summary.isPending} error={summary.error} />
      {summary.data ? <EvidenceSummaryView summary={summary.data} /> : null}
    </>
  )
}
