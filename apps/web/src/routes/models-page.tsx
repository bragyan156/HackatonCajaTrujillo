import { ModelRegistryTable } from '@/features/model_registry/components/model-registry-table'
import { useChangeStage, useModels } from '@/features/model_registry/hooks/use-models'
import { errorMessage } from '@/lib/errors'
import { PageHeader, QueryState } from './page-header'

export function ModelsPage() {
  const models = useModels()
  const change = useChangeStage()
  return (
    <>
      <PageHeader title="Model registry" description="Promote or archive model versions." />
      <QueryState isPending={models.isPending} error={models.error} />
      {change.error ? (
        <p className="text-sm text-destructive">{errorMessage(change.error)}</p>
      ) : null}
      {models.data ? (
        <ModelRegistryTable
          models={models.data}
          onChangeStage={(modelId, version, action) => change.mutate({ modelId, version, action })}
        />
      ) : null}
    </>
  )
}
