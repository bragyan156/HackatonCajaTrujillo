import { zodResolver } from '@hookform/resolvers/zod'
import { Button, Label, NativeSelect } from '@repo/ui'
import { useForm } from 'react-hook-form'
import type { Dataset } from '@/features/dataset/types'
import type { Source } from '@/features/source/types'
import { startExtractionSchema, type StartExtractionValues } from '../schemas/extraction-schema'

interface Props {
  sources: Source[]
  datasets: Dataset[]
  onSubmit: (values: StartExtractionValues) => Promise<unknown> | void
}

export function StartExtractionForm({ sources, datasets, onSubmit }: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<StartExtractionValues>({
    resolver: zodResolver(startExtractionSchema),
    defaultValues: { source_id: '', dataset_id: '' },
  })
  return (
    <form className="space-y-3" onSubmit={handleSubmit(onSubmit)} noValidate>
      <div className="space-y-1.5">
        <Label htmlFor="extraction-source">Source</Label>
        <NativeSelect id="extraction-source" {...register('source_id')}>
          <option value="">Select a source</option>
          {sources.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </NativeSelect>
        {errors.source_id ? (
          <p className="text-sm text-destructive">{errors.source_id.message}</p>
        ) : null}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="extraction-dataset">Target dataset</Label>
        <NativeSelect id="extraction-dataset" {...register('dataset_id')}>
          <option value="">Select a dataset</option>
          {datasets.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </NativeSelect>
        {errors.dataset_id ? (
          <p className="text-sm text-destructive">{errors.dataset_id.message}</p>
        ) : null}
      </div>
      <Button type="submit" disabled={isSubmitting}>
        Start extraction
      </Button>
    </form>
  )
}
