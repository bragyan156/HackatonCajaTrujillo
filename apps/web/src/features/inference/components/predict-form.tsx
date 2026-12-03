import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
import { Bloque } from '@/features/laboratorio/Bloque'
import { AvisoError } from '@/features/laboratorio/EstadoConsulta'
import type { Model } from '@/features/model_registry/types'
import { predictSchema, type PredictValues } from '../schemas/inference-schema'
import type { PredictResult } from '../types'

interface Props {
  models: Model[]
  onSubmit: (values: PredictValues) => Promise<unknown> | void
  result?: PredictResult | undefined
  error?: string | undefined
}

export function PredictForm({ models, onSubmit, result, error }: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<PredictValues>({
    resolver: zodResolver(predictSchema),
    defaultValues: { model_id: '', rows: '[\n  {}\n]' },
  })
  return (
    <div className="space-y-6">
      <form className="grid max-w-xl gap-5" noValidate onSubmit={handleSubmit(onSubmit)}>
        <Campo id="predict-model" etiqueta="Modelo" error={errors.model_id?.message}>
          <SelectorNativo id="predict-model" {...register('model_id')}>
            <option value="">Elige un modelo</option>
            {models.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </SelectorNativo>
        </Campo>
        <Campo id="predict-rows" etiqueta="Filas (arreglo JSON)" error={errors.rows?.message}>
          <textarea id="predict-rows" rows={6} className="campo font-mono" {...register('rows')} />
        </Campo>
        <div>
          <Boton type="submit" variante="principal" disabled={isSubmitting}>
            Predecir
          </Boton>
        </div>
      </form>
      <AvisoError mensaje={error} />
      {result ? (
        <div className="space-y-3" data-testid="predicciones">
          <h3 className="text-cuerpo font-medium text-tinta">Predicciones (modelo v{result.model_version})</h3>
          <Bloque>{JSON.stringify(result.predictions, null, 2)}</Bloque>
        </div>
      ) : null}
    </div>
  )
}
