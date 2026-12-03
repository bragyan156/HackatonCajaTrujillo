import { zodResolver } from '@hookform/resolvers/zod'
import { Button, Input, Label, NativeSelect, Textarea } from '@repo/ui'
import { useForm } from 'react-hook-form'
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
    <form className="space-y-3" onSubmit={handleSubmit(onSubmit)} noValidate>
      {children}
      <div className="space-y-1.5">
        <Label htmlFor="training-target">Target column</Label>
        <Input id="training-target" {...register('target_column')} />
        {errors.target_column ? (
          <p className="text-sm text-destructive">{errors.target_column.message}</p>
        ) : null}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="training-algorithm">Algorithm</Label>
        <NativeSelect id="training-algorithm" {...register('algorithm')}>
          {ALGORITHMS.map((a) => (
            <option key={a} value={a}>
              {a}
            </option>
          ))}
        </NativeSelect>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="training-hyper">Hyperparameters (JSON)</Label>
        <Textarea id="training-hyper" {...register('hyperparameters')} />
        {errors.hyperparameters ? (
          <p className="text-sm text-destructive">{errors.hyperparameters.message}</p>
        ) : null}
      </div>
      <Button type="submit" disabled={disabled || isSubmitting}>
        Start training
      </Button>
    </form>
  )
}
