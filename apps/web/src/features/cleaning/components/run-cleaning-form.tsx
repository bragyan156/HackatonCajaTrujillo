import { Boton } from '@/components/Boton'
import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
import type { CleaningPipeline } from '../types'

interface Props {
  pipelines: CleaningPipeline[]
  pipelineId: string
  onPipelineChange: (id: string) => void
  onRun: () => void
  disabled?: boolean
  children?: React.ReactNode
}

/** Presentational run form; `children` hosts the dataset-version picker container. */
export function RunCleaningForm({ pipelines, pipelineId, onPipelineChange, onRun, disabled, children }: Props) {
  return (
    <div className="grid max-w-xl gap-5">
      <Campo id="run-pipeline" etiqueta="Pipeline">
        <SelectorNativo id="run-pipeline" value={pipelineId} onChange={(e) => onPipelineChange(e.target.value)}>
          <option value="">Elige un pipeline</option>
          {pipelines.map((p) => (
            <option key={p.id} value={p.id}>
              {`${p.name} (${p.steps.length} ${p.steps.length === 1 ? 'paso' : 'pasos'})`}
            </option>
          ))}
        </SelectorNativo>
      </Campo>
      {children}
      <div>
        <Boton variante="principal" onClick={onRun} disabled={disabled}>
          Ejecutar pipeline
        </Boton>
      </div>
    </div>
  )
}
