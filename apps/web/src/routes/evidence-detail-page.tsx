import { Alert, AlertDescription, Button, Card, CardContent, CardHeader, CardTitle } from '@repo/ui'
import { Link, useParams } from 'react-router'
import { EvidenceStatusBadge } from '@/features/evidence/components/evidence-status-badge'
import { ExtractionReviewForm } from '@/features/evidence/components/extraction-review-form'
import { ExtractionView } from '@/features/evidence/components/extraction-view'
import { useCanWriteEvidence } from '@/features/evidence/hooks/use-can-write'
import {
  useConfirmEvidence,
  useCorrectExtraction,
  useEvidence,
  useEvidenceImageUrl,
} from '@/features/evidence/hooks/use-evidence'
import { toExtractedDataIn } from '@/features/evidence/schemas/evidence-schema'
import {
  type Evidence,
  isExtractionPending,
  isReviewable,
  KIND_LABELS,
} from '@/features/evidence/types'
import { errorMessage } from '@/lib/errors'
import { formatDate } from '@/lib/format'
import { PageHeader, QueryState } from './page-header'

export function EvidenceDetailPage() {
  const { evidenceId } = useParams()
  const evidence = useEvidence(evidenceId)
  const image = useEvidenceImageUrl(evidenceId)
  const item = evidence.data
  return (
    <>
      <PageHeader
        title={item ? `Client ${item.client_code}` : 'Evidence'}
        description={
          item ? `${KIND_LABELS[item.kind]} · uploaded ${formatDate(item.created_at)}` : undefined
        }
      >
        {item ? <EvidenceStatusBadge status={item.status} /> : null}
      </PageHeader>
      <QueryState isPending={evidence.isPending} error={evidence.error} />
      {item ? (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <Card>
            <CardContent className="space-y-3 pt-6">
              {image.data ? (
                <a href={image.data} target="_blank" rel="noreferrer">
                  <img
                    src={image.data}
                    alt={`Evidence image of client ${item.client_code}`}
                    className="max-h-[32rem] w-full rounded-md object-contain"
                  />
                </a>
              ) : (
                <p className="text-sm text-muted-foreground">Loading image...</p>
              )}
              {item.description ? <p className="text-sm">{item.description}</p> : null}
            </CardContent>
          </Card>
          {item.kind === 'document' ? <DocumentPanel item={item} /> : null}
        </div>
      ) : null}
      <Link
        className="text-sm text-muted-foreground underline-offset-4 hover:underline"
        to="/evidence"
      >
        Back to evidence
      </Link>
    </>
  )
}

function DocumentPanel({ item }: { item: Evidence }) {
  const canWrite = useCanWriteEvidence()
  const correct = useCorrectExtraction(item.id)
  const confirm = useConfirmEvidence(item.id)
  if (isExtractionPending(item.status)) {
    return (
      <Card>
        <CardContent className="space-y-2 pt-6">
          <p className="text-sm">Reading the data in the image...</p>
          {item.job_id ? (
            <Link
              className="text-sm underline-offset-4 hover:underline"
              to={`/jobs/${item.job_id}`}
            >
              Follow the job
            </Link>
          ) : null}
        </CardContent>
      </Card>
    )
  }
  return (
    <Card>
      <CardHeader>
        <CardTitle>Document data</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {item.status === 'failed' ? (
          <Alert variant="destructive">
            <AlertDescription>
              The data could not be read: {item.error ?? 'unknown error'}.
              {canWrite ? ' You can type it in below.' : null}
            </AlertDescription>
          </Alert>
        ) : null}
        {canWrite && isReviewable(item) ? (
          <>
            <ExtractionReviewForm
              key={item.updated_at}
              evidence={item}
              error={errorMessage(correct.error)}
              onSubmit={async (values) => {
                await correct
                  .mutateAsync(toExtractedDataIn(values, item.extraction?.warnings ?? []))
                  .catch(() => undefined)
              }}
            />
            {item.status === 'needs_review' ? (
              <div className="space-y-2 border-t pt-4">
                <p className="text-sm text-muted-foreground">
                  Confirm once every line matches the image. Only confirmed data reaches the manager
                  summary.
                </p>
                <Button onClick={() => confirm.mutate()} disabled={confirm.isPending}>
                  {confirm.isPending ? 'Confirming...' : 'Confirm data'}
                </Button>
                {confirm.error ? (
                  <p className="text-sm text-destructive">{errorMessage(confirm.error)}</p>
                ) : null}
              </div>
            ) : null}
          </>
        ) : item.extraction ? (
          <>
            {item.confirmed_at ? (
              <p className="text-sm text-muted-foreground">
                Confirmed {formatDate(item.confirmed_at)}
              </p>
            ) : (
              <p className="text-sm text-muted-foreground">Waiting for an advisor to review it.</p>
            )}
            <ExtractionView data={item.extraction} />
          </>
        ) : null}
      </CardContent>
    </Card>
  )
}
