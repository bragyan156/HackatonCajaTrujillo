import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import { Campo } from '@/features/laboratorio/Campo'
import { AvisoError } from '@/features/laboratorio/EstadoConsulta'
import { createDatasetSchema, type CreateDatasetValues } from '../schemas/dataset-schema'

interface Props {
  onSubmit: (values: CreateDatasetValues) => Promise<unknown> | void
  error?: string | undefined
}

export function CreateDatasetForm({ onSubmit, error }: Props) {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CreateDatasetValues>({ resolver: zodResolver(createDatasetSchema) })

  return (
    <form
      className="grid max-w-xl gap-5"
      noValidate
      onSubmit={handleSubmit(async (values) => {
        await onSubmit(values)
        reset()
      })}
    >
      <Campo id="dataset-name" etiqueta="Nombre" error={errors.name?.message}>
        <input id="dataset-name" className="campo" aria-invalid={Boolean(errors.name)} {...register('name')} />
      </Campo>
      <Campo id="dataset-description" etiqueta="Descripción" error={errors.description?.message}>
        <textarea id="dataset-description" rows={3} className="campo" {...register('description')} />
      </Campo>
      <AvisoError mensaje={error} />
      <div>
        <Boton type="submit" variante="principal" disabled={isSubmitting}>
          Crear dataset
        </Boton>
      </div>
    </form>
  )
}
