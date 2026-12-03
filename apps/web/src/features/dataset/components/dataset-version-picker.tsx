import { Label, NativeSelect } from '@repo/ui'
import { useDataset, useDatasets } from '../hooks/use-datasets'

interface Props {
  datasetId: string
  versionId: string
  onChange: (datasetId: string, versionId: string) => void
  idPrefix?: string
}

/** Container: lists datasets and the versions of the selected one. */
export function DatasetVersionPicker({
  datasetId,
  versionId,
  onChange,
  idPrefix = 'picker',
}: Props) {
  const datasets = useDatasets()
  const detail = useDataset(datasetId || undefined)
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <div className="space-y-1.5">
        <Label htmlFor={`${idPrefix}-dataset`}>Dataset</Label>
        <NativeSelect
          id={`${idPrefix}-dataset`}
          value={datasetId}
          onChange={(e) => onChange(e.target.value, '')}
        >
          <option value="">Select a dataset</option>
          {datasets.data?.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </NativeSelect>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor={`${idPrefix}-version`}>Version</Label>
        <NativeSelect
          id={`${idPrefix}-version`}
          value={versionId}
          onChange={(e) => onChange(datasetId, e.target.value)}
        >
          <option value="">Select a version</option>
          {detail.data?.versions.map((v) => (
            <option key={v.id} value={v.id}>{`v${v.version}`}</option>
          ))}
        </NativeSelect>
      </div>
    </div>
  )
}
