import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, AlertDescription, Button, Input, Label, Textarea } from '@repo/ui'
import { useForm } from 'react-hook-form'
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
      className="space-y-3"
      noValidate
      onSubmit={handleSubmit(async (values) => {
        await onSubmit(values)
        reset()
      })}
    >
      <div className="space-y-1.5">
        <Label htmlFor="dataset-name">Name</Label>
        <Input id="dataset-name" aria-invalid={Boolean(errors.name)} {...register('name')} />
        {errors.name ? <p className="text-sm text-destructive">{errors.name.message}</p> : null}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="dataset-description">Description</Label>
        <Textarea id="dataset-description" {...register('description')} />
        {errors.description ? (
          <p className="text-sm text-destructive">{errors.description.message}</p>
        ) : null}
      </div>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      <Button type="submit" disabled={isSubmitting}>
        Create dataset
      </Button>
    </form>
  )
}
