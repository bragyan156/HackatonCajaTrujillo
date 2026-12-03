import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, AlertDescription, Button, Label, NativeSelect, Textarea } from '@repo/ui'
import { useForm } from 'react-hook-form'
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
    <div className="space-y-4">
      <form className="space-y-3" noValidate onSubmit={handleSubmit(onSubmit)}>
        <div className="space-y-1.5">
          <Label htmlFor="predict-model">Model</Label>
          <NativeSelect id="predict-model" {...register('model_id')}>
            <option value="">Select a model</option>
            {models.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </NativeSelect>
          {errors.model_id ? (
            <p className="text-sm text-destructive">{errors.model_id.message}</p>
          ) : null}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="predict-rows">Rows (JSON array)</Label>
          <Textarea id="predict-rows" className="font-mono" rows={6} {...register('rows')} />
          {errors.rows ? <p className="text-sm text-destructive">{errors.rows.message}</p> : null}
        </div>
        <Button type="submit" disabled={isSubmitting}>
          Predict
        </Button>
      </form>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      {result ? (
        <div className="space-y-1" data-testid="predictions">
          <h3 className="font-semibold">Predictions (model v{result.model_version})</h3>
          <pre className="rounded-md bg-muted p-3 text-sm">
            {JSON.stringify(result.predictions, null, 2)}
          </pre>
        </div>
      ) : null}
    </div>
  )
}
