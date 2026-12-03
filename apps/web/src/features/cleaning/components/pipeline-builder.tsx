import { zodResolver } from '@hookform/resolvers/zod'
import { Button, Input, Label, NativeSelect } from '@repo/ui'
import { ArrowDown, ArrowUp, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import type { Dataset } from '@/features/dataset/types'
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
    <div className="space-y-6">
      <form
        className="flex flex-wrap items-end gap-3"
        noValidate
        onSubmit={stepForm.handleSubmit((values) => {
          setSteps((current) =>
            addStep(current, { type: values.type, params: parseJsonObject(values.params) }),
          )
          stepForm.reset()
        })}
      >
        <div className="space-y-1.5">
          <Label htmlFor="step-type">Step type</Label>
          <NativeSelect id="step-type" {...stepForm.register('type')}>
            {STEP_TYPES.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </NativeSelect>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="step-params">Params (JSON)</Label>
          <Input id="step-params" {...stepForm.register('params')} />
          {stepForm.formState.errors.params ? (
            <p className="text-sm text-destructive">{stepForm.formState.errors.params.message}</p>
          ) : null}
        </div>
        <Button type="submit" variant="outline">
          Add step
        </Button>
      </form>

      <ol className="space-y-2" aria-label="Pipeline steps">
        {steps.map((step, index) => (
          <li
            key={`${step.type}-${index}`}
            className="flex items-center gap-2 rounded-md border p-2 text-sm"
          >
            <span className="font-mono text-muted-foreground">{index + 1}.</span>
            <span className="font-medium">{step.type}</span>
            <code className="flex-1 truncate text-xs text-muted-foreground">
              {JSON.stringify(step.params)}
            </code>
            <Button
              size="icon"
              variant="ghost"
              aria-label={`Move step ${index + 1} up`}
              disabled={index === 0}
              onClick={() => setSteps((s) => moveStep(s, index, -1))}
            >
              <ArrowUp className="size-4" />
            </Button>
            <Button
              size="icon"
              variant="ghost"
              aria-label={`Move step ${index + 1} down`}
              disabled={index === steps.length - 1}
              onClick={() => setSteps((s) => moveStep(s, index, 1))}
            >
              <ArrowDown className="size-4" />
            </Button>
            <Button
              size="icon"
              variant="ghost"
              aria-label={`Remove step ${index + 1}`}
              onClick={() => setSteps((s) => removeStep(s, index))}
            >
              <Trash2 className="size-4" />
            </Button>
          </li>
        ))}
        {steps.length === 0 ? (
          <li className="text-sm text-muted-foreground">No steps yet.</li>
        ) : null}
      </ol>

      <form
        className="grid max-w-xl gap-3"
        noValidate
        onSubmit={metaForm.handleSubmit(async (values) => {
          await onSave({ ...values, steps })
          setSteps([])
          metaForm.reset()
        })}
      >
        <div className="space-y-1.5">
          <Label htmlFor="pipeline-name">Pipeline name</Label>
          <Input id="pipeline-name" {...metaForm.register('name')} />
          {metaForm.formState.errors.name ? (
            <p className="text-sm text-destructive">{metaForm.formState.errors.name.message}</p>
          ) : null}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="pipeline-dataset">Dataset</Label>
          <NativeSelect id="pipeline-dataset" {...metaForm.register('dataset_id')}>
            <option value="">Select a dataset</option>
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </NativeSelect>
          {metaForm.formState.errors.dataset_id ? (
            <p className="text-sm text-destructive">
              {metaForm.formState.errors.dataset_id.message}
            </p>
          ) : null}
        </div>
        <Button type="submit" disabled={steps.length === 0}>
          Save pipeline
        </Button>
      </form>
    </div>
  )
}
