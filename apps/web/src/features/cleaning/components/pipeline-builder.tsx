import { zodResolver } from '@hookform/resolvers/zod'
import { ArrowDownIcon, ArrowUpIcon, TrashIcon } from '@phosphor-icons/react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Boton } from '@/components/Boton'
import type { Dataset } from '@/features/dataset/types'
import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
import { parseJsonObject } from '@/lib/json'
import {
  addStepSchema,
  pipelineMetaSchema,
  type AddStepValues,
  type PipelineMetaValues,
} from '../schemas/cleaning-schema'
import { addStep, moveStep, removeStep } from '../steps'
import { STEP_TYPES, type CleaningStep } from '../types'

interface Props {
  datasets: Dataset[]
  onSave: (pipeline: {
    name: string
    dataset_id: string
    steps: CleaningStep[]
  }) => Promise<unknown> | void
}

const BOTON_ICONO =
  'inline-flex size-9 items-center justify-center rounded-control text-gris transition-colors hover:bg-hover hover:text-tinta disabled:pointer-events-none disabled:opacity-40'

/** Presentational: owns only the draft step list; saving is delegated to `onSave`. */
export function PipelineBuilder({ datasets, onSave }: Props) {
  const [steps, setSteps] = useState<CleaningStep[]>([])
  const stepForm = useForm<AddStepValues>({
    resolver: zodResolver(addStepSchema),
    defaultValues: { type: 'dedupe', params: '{}' },
  })
  const metaForm = useForm<PipelineMetaValues>({
    resolver: zodResolver(pipelineMetaSchema),
    defaultValues: { name: '', dataset_id: '' },
  })

  return (
    <div className="space-y-8">
      <form
        className="grid max-w-xl gap-5 sm:grid-cols-[1fr_1.4fr_auto] sm:items-start"
        noValidate
        onSubmit={stepForm.handleSubmit((values) => {
          setSteps((current) => addStep(current, { type: values.type, params: parseJsonObject(values.params) }))
          stepForm.reset()
        })}
      >
        <Campo id="step-type" etiqueta="Tipo de paso">
          <SelectorNativo id="step-type" {...stepForm.register('type')}>
            {STEP_TYPES.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </SelectorNativo>
        </Campo>
        <Campo id="step-params" etiqueta="Parámetros (JSON)" error={stepForm.formState.errors.params?.message}>
          <input id="step-params" className="campo font-mono" {...stepForm.register('params')} />
        </Campo>
        <div className="sm:pt-7">
          <Boton type="submit">Agregar paso</Boton>
        </div>
      </form>

      <ol className="space-y-2" aria-label="Pasos del pipeline">
        {steps.map((step, index) => (
          <li
            key={`${step.type}-${index}`}
            className="flex items-center gap-3 rounded-superficie border border-divisor bg-superficie px-4 py-2 text-dato"
          >
            <span className="numero text-gris">{index + 1}.</span>
            <span className="font-medium text-white">{step.type}</span>
            <code className="flex-1 truncate text-meta text-gris">{JSON.stringify(step.params)}</code>
            <button
              type="button"
              className={BOTON_ICONO}
              aria-label={`Subir paso ${index + 1}`}
              disabled={index === 0}
              onClick={() => setSteps((s) => moveStep(s, index, -1))}
            >
              <ArrowUpIcon className="size-4" aria-hidden />
            </button>
            <button
              type="button"
              className={BOTON_ICONO}
              aria-label={`Bajar paso ${index + 1}`}
              disabled={index === steps.length - 1}
              onClick={() => setSteps((s) => moveStep(s, index, 1))}
            >
              <ArrowDownIcon className="size-4" aria-hidden />
            </button>
            <button
              type="button"
              className={BOTON_ICONO}
              aria-label={`Quitar paso ${index + 1}`}
              onClick={() => setSteps((s) => removeStep(s, index))}
            >
              <TrashIcon className="size-4" aria-hidden />
            </button>
          </li>
        ))}
        {steps.length === 0 ? <li className="text-dato text-gris">Aún no hay pasos.</li> : null}
      </ol>

      <form
        className="grid max-w-xl gap-5"
        noValidate
        onSubmit={metaForm.handleSubmit(async (values) => {
          await onSave({ ...values, steps })
          setSteps([])
          metaForm.reset()
        })}
      >
        <Campo id="pipeline-name" etiqueta="Nombre del pipeline" error={metaForm.formState.errors.name?.message}>
          <input id="pipeline-name" className="campo" {...metaForm.register('name')} />
        </Campo>
        <Campo id="pipeline-dataset" etiqueta="Dataset del pipeline" error={metaForm.formState.errors.dataset_id?.message}>
          <SelectorNativo id="pipeline-dataset" {...metaForm.register('dataset_id')}>
            <option value="">Elige un dataset</option>
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </SelectorNativo>
        </Campo>
        <div>
          <Boton type="submit" variante="principal" disabled={steps.length === 0}>
            Guardar pipeline
          </Boton>
        </div>
      </form>
    </div>
  )
}
