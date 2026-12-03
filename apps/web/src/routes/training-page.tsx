import { Card, CardContent, CardHeader, CardTitle } from '@repo/ui'
import { useState } from 'react'
import { DatasetVersionPicker } from '@/features/dataset/components/dataset-version-picker'
import { JobAcceptedNotice } from '@/features/job/components/job-link'
import { StartTrainingForm } from '@/features/training/components/start-training-form'
import { TrainingJobsTable } from '@/features/training/components/training-jobs-table'
import { useStartTraining, useTrainingJobs } from '@/features/training/hooks/use-training'
import { errorMessage } from '@/lib/errors'
import { parseJsonObject } from '@/lib/json'
import { PageHeader, QueryState } from './page-header'

export function TrainingPage() {
  const jobs = useTrainingJobs()
  const start = useStartTraining()
  const [target, setTarget] = useState({ datasetId: '', versionId: '' })
  return (
    <>
      <PageHeader title="Training" description="Train a model on a dataset version." />
      <Card>
        <CardHeader>
          <CardTitle>Start training</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <StartTrainingForm
            disabled={!target.versionId}
            onSubmit={async (values) => {
              await start
                .mutateAsync({
                  dataset_version_id: target.versionId,
                  target_column: values.target_column,
                  algorithm: values.algorithm,
                  hyperparameters: parseJsonObject(values.hyperparameters),
                })
                .catch(() => undefined)
            }}
          >
            <DatasetVersionPicker
              idPrefix="train"
              datasetId={target.datasetId}
              versionId={target.versionId}
              onChange={(datasetId, versionId) => setTarget({ datasetId, versionId })}
            />
          </StartTrainingForm>
          {start.data ? <JobAcceptedNotice jobId={start.data.job_id} /> : null}
          {start.error ? (
            <p className="text-sm text-destructive">{errorMessage(start.error)}</p>
          ) : null}
        </CardContent>
      </Card>
      <QueryState isPending={jobs.isPending} error={jobs.error} />
      {jobs.data ? <TrainingJobsTable jobs={jobs.data} /> : null}
    </>
  )
}
