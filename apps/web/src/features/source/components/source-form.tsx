import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, AlertDescription, Button, Input, Label, NativeSelect, Textarea } from '@repo/ui'
import { useForm } from 'react-hook-form'
import { createSourceSchema, type CreateSourceValues } from '../schemas/source-schema'
import { SOURCE_TYPES } from '../types'

interface Props {
  onSubmit: (values: CreateSourceValues) => Promise<unknown> | void
  error?: string | undefined
}

export function SourceForm({ onSubmit, error }: Props) {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CreateSourceValues>({
    resolver: zodResolver(createSourceSchema),
    defaultValues: { type: 'file', config: '{}', credentials: '' },
  })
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
        <Label htmlFor="source-name">Name</Label>
        <Input id="source-name" {...register('name')} />
        {errors.name ? <p className="text-sm text-destructive">{errors.name.message}</p> : null}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="source-type">Type</Label>
        <NativeSelect id="source-type" {...register('type')}>
          {SOURCE_TYPES.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </NativeSelect>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="source-config">Config (JSON)</Label>
        <Textarea id="source-config" {...register('config')} />
        {errors.config ? <p className="text-sm text-destructive">{errors.config.message}</p> : null}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="source-credentials">Credentials (JSON, optional, stored encrypted)</Label>
        <Textarea id="source-credentials" {...register('credentials')} />
        {errors.credentials ? (
          <p className="text-sm text-destructive">{errors.credentials.message}</p>
        ) : null}
      </div>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      <Button type="submit" disabled={isSubmitting}>
        Add source
      </Button>
    </form>
  )
}
