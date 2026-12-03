import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
import { startTrainingSchema, type StartTrainingValues } from '../schemas/training-schema'
import { ALGORITHMS } from '../types'

interface Props {
  onSubmit: (values: StartTrainingValues) => Promise<unknown> | void
  disabled?: boolean
  children?: React.ReactNode
}

/** `children` hosts the dataset-version picker container. */
export function StartTrainingForm({ onSubmit, disabled, children }: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<StartTrainingValues>({
    resolver: zodResolver(startTrainingSchema),
    defaultValues: { target_column: '', algorithm: 'random_forest', hyperparameters: '{}' },
  })
  return (
    <form className="grid max-w-xl gap-5" onSubmit={handleSubmit(onSubmit)} noValidate>
      {children}
      <Campo id="training-target" etiqueta="Columna objetivo" error={errors.target_column?.message}>
        <input id="training-target" className="campo" {...register('target_column')} />
      </Campo>
      <Campo id="training-algorithm" etiqueta="Algoritmo">
        <SelectorNativo id="training-algorithm" {...register('algorithm')}>
          {ALGORITHMS.map((a) => (
            <option key={a} value={a}>
              {a}
            </option>
          ))}
        </SelectorNativo>
      </Campo>
      <Campo id="training-hyper" etiqueta="Hiperparámetros (JSON)" error={errors.hyperparameters?.message}>
        <textarea id="training-hyper" rows={3} className="campo font-mono" {...register('hyperparameters')} />
      </Campo>
      <div>
        <Boton type="submit" variante="principal" disabled={disabled || isSubmitting}>
          Iniciar entrenamiento
        </Boton>
      </div>
    </form>
  )
}
