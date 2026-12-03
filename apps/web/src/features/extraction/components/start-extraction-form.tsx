import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import type { Dataset } from '@/features/dataset/types'
import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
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
    <form className="grid max-w-xl gap-5" onSubmit={handleSubmit(onSubmit)} noValidate>
      <Campo id="extraction-source" etiqueta="Fuente" error={errors.source_id?.message}>
        <SelectorNativo id="extraction-source" {...register('source_id')}>
          <option value="">Elige una fuente</option>
          {sources.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </SelectorNativo>
      </Campo>
      <Campo id="extraction-dataset" etiqueta="Dataset destino" error={errors.dataset_id?.message}>
        <SelectorNativo id="extraction-dataset" {...register('dataset_id')}>
          <option value="">Elige un dataset</option>
          {datasets.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </SelectorNativo>
      </Campo>
      <div>
        <Boton type="submit" variante="principal" disabled={isSubmitting}>
          Iniciar extracción
        </Boton>
      </div>
    </form>
  )
}
