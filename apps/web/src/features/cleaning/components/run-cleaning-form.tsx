import { Button, Label, NativeSelect } from '@repo/ui'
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
export function RunCleaningForm({
  pipelines,
  pipelineId,
  onPipelineChange,
  onRun,
  disabled,
  children,
}: Props) {
  return (
    <div className="space-y-3">
      <div className="space-y-1.5">
        <Label htmlFor="run-pipeline">Pipeline</Label>
        <NativeSelect
          id="run-pipeline"
          value={pipelineId}
          onChange={(e) => onPipelineChange(e.target.value)}
        >
          <option value="">Select a pipeline</option>
          {pipelines.map((p) => (
            <option key={p.id} value={p.id}>{`${p.name} (${p.steps.length} steps)`}</option>
          ))}
        </NativeSelect>
      </div>
      {children}
      <Button onClick={onRun} disabled={disabled}>
        Run pipeline
      </Button>
    </div>
  )
}
