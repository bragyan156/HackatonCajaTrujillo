import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
import { AvisoError } from '@/features/laboratorio/EstadoConsulta'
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
      className="grid max-w-xl gap-5"
      noValidate
      onSubmit={handleSubmit(async (values) => {
        await onSubmit(values)
        reset()
      })}
    >
      <Campo id="source-name" etiqueta="Nombre" error={errors.name?.message}>
        <input id="source-name" className="campo" {...register('name')} />
      </Campo>
      <Campo id="source-type" etiqueta="Tipo">
        <SelectorNativo id="source-type" {...register('type')}>
          {SOURCE_TYPES.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </SelectorNativo>
      </Campo>
      <Campo id="source-config" etiqueta="Configuración (JSON)" error={errors.config?.message}>
        <textarea id="source-config" rows={3} className="campo font-mono" {...register('config')} />
      </Campo>
      <Campo
        id="source-credentials"
        etiqueta="Credenciales (JSON, opcional, se guardan cifradas)"
        error={errors.credentials?.message}
      >
        <textarea id="source-credentials" rows={3} className="campo font-mono" {...register('credentials')} />
      </Campo>
      <AvisoError mensaje={error} />
      <div>
        <Boton type="submit" variante="principal" disabled={isSubmitting}>
          Agregar fuente
        </Boton>
      </div>
    </form>
  )
}
