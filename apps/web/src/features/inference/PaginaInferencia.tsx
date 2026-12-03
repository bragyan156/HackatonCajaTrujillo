import { Seccion } from '@/components/Seccion'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { useModels } from '@/features/model_registry/hooks/use-models'
import { errorMessage } from '@/lib/errors'
import { tryParseJson } from '@/lib/json'
import { PredictForm } from './components/predict-form'
import { usePredict } from './hooks/use-predict'

/** Predictions only read the model, so they stay available for the read-only profile. */
export function PaginaInferencia() {
  const models = useModels()
  const predict = usePredict()
  return (
    <PaginaLab titulo="Inferencia" descripcion="Envía filas en JSON a un modelo y revisa sus predicciones.">
      <Seccion titulo="Probar un modelo">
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
      </Seccion>
    </PaginaLab>
  )
}
