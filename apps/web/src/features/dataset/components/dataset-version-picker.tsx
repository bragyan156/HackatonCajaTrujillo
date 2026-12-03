import { Campo, SelectorNativo } from '@/features/laboratorio/Campo'
import { useDataset, useDatasets } from '../hooks/use-datasets'

interface Props {
  datasetId: string
  versionId: string
  onChange: (datasetId: string, versionId: string) => void
  idPrefix?: string
}

/** Container: lists datasets and the versions of the selected one. */
export function DatasetVersionPicker({ datasetId, versionId, onChange, idPrefix = 'picker' }: Props) {
  const datasets = useDatasets()
  const detail = useDataset(datasetId || undefined)
  return (
    <div className="grid gap-5 sm:grid-cols-2">
      <Campo id={`${idPrefix}-dataset`} etiqueta="Dataset">
        <SelectorNativo id={`${idPrefix}-dataset`} value={datasetId} onChange={(e) => onChange(e.target.value, '')}>
          <option value="">Selecciona un dataset</option>
          {datasets.data?.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </SelectorNativo>
      </Campo>
      <Campo id={`${idPrefix}-version`} etiqueta="Versión">
        <SelectorNativo id={`${idPrefix}-version`} value={versionId} onChange={(e) => onChange(datasetId, e.target.value)}>
          <option value="">Selecciona una versión</option>
          {detail.data?.versions.map((v) => (
            <option key={v.id} value={v.id}>{`v${v.version}`}</option>
          ))}
        </SelectorNativo>
      </Campo>
    </div>
  )
}
