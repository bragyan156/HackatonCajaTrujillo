import { Card, CardContent, CardHeader, CardTitle } from '@repo/ui'
import { useDatasets } from '@/features/dataset/hooks/use-datasets'
import { ExtractionRunsTable } from '@/features/extraction/components/extraction-runs-table'
import { StartExtractionForm } from '@/features/extraction/components/start-extraction-form'
import { useExtractions, useStartExtraction } from '@/features/extraction/hooks/use-extractions'
import { JobAcceptedNotice } from '@/features/job/components/job-link'
import { useSources } from '@/features/source/hooks/use-sources'
import { errorMessage } from '@/lib/errors'
import { PageHeader, QueryState } from './page-header'

export function ExtractionsPage() {
  const runs = useExtractions()
  const sources = useSources()
  const datasets = useDatasets()
  const start = useStartExtraction()
  return (
    <>
      <PageHeader title="Extraction" description="Pull raw data from a source into a dataset." />
      <Card>
        <CardHeader>
          <CardTitle>Start extraction</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <StartExtractionForm
            sources={sources.data ?? []}
            datasets={datasets.data ?? []}
            onSubmit={async (values) => {
              await start.mutateAsync(values).catch(() => undefined)
            }}
          />
          {start.data ? <JobAcceptedNotice jobId={start.data.job_id} /> : null}
          {start.error ? (
            <p className="text-sm text-destructive">{errorMessage(start.error)}</p>
          ) : null}
        </CardContent>
      </Card>
      <QueryState isPending={runs.isPending} error={runs.error} />
      {runs.data ? <ExtractionRunsTable runs={runs.data} /> : null}
    </>
  )
}
