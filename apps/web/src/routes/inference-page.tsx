import { PredictForm } from '@/features/inference/components/predict-form'
import { usePredict } from '@/features/inference/hooks/use-predict'
import { useModels } from '@/features/model_registry/hooks/use-models'
import { errorMessage } from '@/lib/errors'
import { tryParseJson } from '@/lib/json'
import { PageHeader } from './page-header'

export function InferencePage() {
  const models = useModels()
  const predict = usePredict()
  return (
    <>
      <PageHeader
        title="Inference playground"
        description="Send JSON rows to a model and see the predictions."
      />
      <PredictForm
        models={models.data ?? []}
        result={predict.data}
        error={errorMessage(predict.error)}
        onSubmit={async (values) => {
          await predict
            .mutateAsync({
              model_id: values.model_id,
              rows: tryParseJson(values.rows) as Record<string, unknown>[],
            })
            .catch(() => undefined)
        }}
      />
    </>
  )
}
