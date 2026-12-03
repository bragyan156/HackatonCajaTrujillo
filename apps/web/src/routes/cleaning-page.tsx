import { Card, CardContent, CardHeader, CardTitle } from '@repo/ui'
import { useState } from 'react'
import { PipelineBuilder } from '@/features/cleaning/components/pipeline-builder'
import { RunCleaningForm } from '@/features/cleaning/components/run-cleaning-form'
import {
  useCreatePipeline,
  usePipelines,
  useStartCleaningRun,
} from '@/features/cleaning/hooks/use-cleaning'
import { DatasetVersionPicker } from '@/features/dataset/components/dataset-version-picker'
import { useDatasets } from '@/features/dataset/hooks/use-datasets'
import { JobAcceptedNotice } from '@/features/job/components/job-link'
import { errorMessage } from '@/lib/errors'
import { PageHeader } from './page-header'

export function CleaningPage() {
  const datasets = useDatasets()
  const pipelines = usePipelines()
  const create = useCreatePipeline()
  const run = useStartCleaningRun()
  const [pipelineId, setPipelineId] = useState('')
  const [target, setTarget] = useState({ datasetId: '', versionId: '' })
  return (
    <>
      <PageHeader
        title="Cleaning"
        description="Build an ordered pipeline, then run it on a dataset version."
      />
      <Card>
        <CardHeader>
          <CardTitle>Pipeline builder</CardTitle>
        </CardHeader>
        <CardContent>
          <PipelineBuilder
            datasets={datasets.data ?? []}
            onSave={async (pipeline) => {
              await create.mutateAsync(pipeline).catch(() => undefined)
            }}
          />
          {create.error ? (
            <p className="mt-2 text-sm text-destructive">{errorMessage(create.error)}</p>
          ) : null}
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Run pipeline</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <RunCleaningForm
            pipelines={pipelines.data ?? []}
            pipelineId={pipelineId}
            onPipelineChange={setPipelineId}
            disabled={!pipelineId || !target.versionId || run.isPending}
            onRun={() =>
              run.mutate({ pipeline_id: pipelineId, dataset_version_id: target.versionId })
            }
          >
            <DatasetVersionPicker
              idPrefix="clean"
              datasetId={target.datasetId}
              versionId={target.versionId}
              onChange={(datasetId, versionId) => setTarget({ datasetId, versionId })}
            />
          </RunCleaningForm>
          {run.data ? <JobAcceptedNotice jobId={run.data.job_id} /> : null}
          {run.error ? <p className="text-sm text-destructive">{errorMessage(run.error)}</p> : null}
        </CardContent>
      </Card>
    </>
  )
}
