import { Card, CardContent, CardHeader, CardTitle } from '@repo/ui'
import { CreateDatasetForm } from '@/features/dataset/components/create-dataset-form'
import { DatasetList } from '@/features/dataset/components/dataset-list'
import { useCreateDataset, useDatasets } from '@/features/dataset/hooks/use-datasets'
import { errorMessage } from '@/lib/errors'
import { PageHeader, QueryState } from './page-header'

export function DatasetsPage() {
  const datasets = useDatasets()
  const create = useCreateDataset()
  return (
    <>
      <PageHeader title="Datasets" description="Immutable, versioned datasets." />
      <Card>
        <CardHeader>
          <CardTitle>New dataset</CardTitle>
        </CardHeader>
        <CardContent>
          <CreateDatasetForm
            error={errorMessage(create.error)}
            onSubmit={async ({ name, description }) => {
              await create
                .mutateAsync({ name, ...(description ? { description } : {}) })
                .catch(() => undefined)
            }}
          />
        </CardContent>
      </Card>
      <QueryState isPending={datasets.isPending} error={datasets.error} />
      {datasets.data ? <DatasetList datasets={datasets.data} /> : null}
    </>
  )
}
