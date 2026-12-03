import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@repo/ui'
import { useState } from 'react'
import { useParams } from 'react-router'
import { CsvUpload } from '@/features/dataset/components/csv-upload'
import { QualityReportPanel } from '@/features/dataset/components/quality-report-panel'
import { VersionDiffView } from '@/features/dataset/components/version-diff-view'
import { VersionPreviewTable } from '@/features/dataset/components/version-preview-table'
import { VersionsTable } from '@/features/dataset/components/versions-table'
import {
  useDataset,
  useUploadCsv,
  useVersionDiff,
  useVersionPreview,
} from '@/features/dataset/hooks/use-datasets'
import { errorMessage } from '@/lib/errors'
import { useUiStore } from '@/stores/ui-store'
import { PageHeader, QueryState } from './page-header'

export function DatasetDetailPage() {
  const { datasetId = '' } = useParams()
  const dataset = useDataset(datasetId)
  const upload = useUploadCsv(datasetId)
  const selectDataset = useUiStore((s) => s.selectDataset)
  const [previewId, setPreviewId] = useState<string>()
  const [diffIds, setDiffIds] = useState<{ from: string; to: string }>({ from: '', to: '' })
  const preview = useVersionPreview(datasetId, previewId)
  const diff = useVersionDiff(datasetId, diffIds.from, diffIds.to)

  if (!dataset.data) return <QueryState isPending={dataset.isPending} error={dataset.error} />
  const versions = dataset.data.versions
  const selected = versions.find((v) => v.id === previewId) ?? versions[0]
  selectDataset(datasetId)

  return (
    <>
      <PageHeader title={dataset.data.name} description={dataset.data.description ?? undefined} />
      <Card>
        <CardHeader>
          <CardTitle>Upload data</CardTitle>
        </CardHeader>
        <CardContent>
          <CsvUpload
            pending={upload.isPending}
            error={errorMessage(upload.error)}
            onUpload={(file) => upload.mutate(file)}
          />
        </CardContent>
      </Card>
      <Tabs defaultValue="versions">
        <TabsList>
          <TabsTrigger value="versions">Versions</TabsTrigger>
          <TabsTrigger value="diff">Diff</TabsTrigger>
          <TabsTrigger value="quality">Quality</TabsTrigger>
        </TabsList>
        <TabsContent value="versions" className="space-y-4">
          <VersionsTable
            versions={versions}
            selectedId={previewId}
            onSelect={(v) => setPreviewId(v.id)}
          />
          {previewId ? (
            <>
              <QueryState isPending={preview.isPending} error={preview.error} />
              {preview.data ? <VersionPreviewTable preview={preview.data} /> : null}
            </>
          ) : null}
        </TabsContent>
        <TabsContent value="diff">
          <VersionDiffView
            versions={versions}
            fromId={diffIds.from}
            toId={diffIds.to}
            onChange={(from, to) => setDiffIds({ from, to })}
            diff={diff.data}
            loading={diff.isFetching}
          />
        </TabsContent>
        <TabsContent value="quality">
          <QualityReportPanel version={selected} />
        </TabsContent>
      </Tabs>
    </>
  )
}
