import { useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { Pestanas } from '@/components/Pestanas'
import { Seccion } from '@/components/Seccion'
import { useSesion } from '@/app/sesion'
import { AvisoSoloLectura } from '@/features/laboratorio/AvisoSoloLectura'
import { EstadoConsulta } from '@/features/laboratorio/EstadoConsulta'
import { PaginaLab } from '@/features/laboratorio/PaginaLab'
import { errorMessage } from '@/lib/errors'
import { useUiStore } from '@/stores/ui-store'
import { CsvUpload } from './components/csv-upload'
import { QualityReportPanel } from './components/quality-report-panel'
import { VersionDiffView } from './components/version-diff-view'
import { VersionPreviewTable } from './components/version-preview-table'
import { VersionsTable } from './components/versions-table'
import { useDataset, useUploadCsv, useVersionDiff, useVersionPreview } from './hooks/use-datasets'

const PESTANAS = [
  { id: 'versions', titulo: 'Versiones' },
  { id: 'diff', titulo: 'Diferencias' },
  { id: 'quality', titulo: 'Calidad' },
]

export function PaginaDetalleDataset() {
  const { datasetId = '' } = useParams()
  const { soloLectura } = useSesion()
  const dataset = useDataset(datasetId)
  const upload = useUploadCsv(datasetId)
  const selectDataset = useUiStore((s) => s.selectDataset)
  const [pestana, setPestana] = useState('versions')
  const [previewId, setPreviewId] = useState<string>()
  const [diffIds, setDiffIds] = useState<{ from: string; to: string }>({ from: '', to: '' })
  const preview = useVersionPreview(datasetId, previewId)
  const diff = useVersionDiff(datasetId, diffIds.from, diffIds.to)
  useEffect(() => selectDataset(datasetId), [selectDataset, datasetId])

  if (!dataset.data) {
    return (
      <PaginaLab titulo="Dataset">
        <EstadoConsulta cargando={dataset.isPending} error={dataset.error} />
      </PaginaLab>
    )
  }
  const versions = dataset.data.versions
  const selected = versions.find((v) => v.id === previewId) ?? versions[0]

  return (
    <PaginaLab titulo={dataset.data.name} descripcion={dataset.data.description ?? undefined}>
      <Seccion titulo="Subir datos">
        {soloLectura ? (
          <AvisoSoloLectura />
        ) : (
          <CsvUpload pending={upload.isPending} error={errorMessage(upload.error)} onUpload={(file) => upload.mutate(file)} />
        )}
      </Seccion>
      <Seccion titulo="Versiones y calidad">
        <Pestanas etiqueta="Vistas del dataset" items={PESTANAS} valor={pestana} cambiar={setPestana}>
          {pestana === 'versions' ? (
            <div className="space-y-6">
              <VersionsTable versions={versions} selectedId={previewId} onSelect={(v) => setPreviewId(v.id)} />
              {previewId ? (
                <>
                  <EstadoConsulta cargando={preview.isPending} error={preview.error} />
                  {preview.data ? <VersionPreviewTable preview={preview.data} /> : null}
                </>
              ) : null}
            </div>
          ) : null}
          {pestana === 'diff' ? (
            <VersionDiffView
              versions={versions}
              fromId={diffIds.from}
              toId={diffIds.to}
              onChange={(from, to) => setDiffIds({ from, to })}
              diff={diff.data}
              loading={diff.isFetching}
            />
          ) : null}
          {pestana === 'quality' ? <QualityReportPanel version={selected} /> : null}
        </Pestanas>
      </Seccion>
    </PaginaLab>
  )
}
