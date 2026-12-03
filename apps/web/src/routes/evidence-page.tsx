import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  NativeSelect,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@repo/ui'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { EvidenceList } from '@/features/evidence/components/evidence-list'
import { EvidenceUploadForm } from '@/features/evidence/components/evidence-upload-form'
import { useCanWriteEvidence } from '@/features/evidence/hooks/use-can-write'
import { useEvidenceList, useUploadEvidence } from '@/features/evidence/hooks/use-evidence'
import { type EvidenceKind, KIND_LABELS } from '@/features/evidence/types'
import { errorMessage } from '@/lib/errors'
import { PageHeader, QueryState } from './page-header'

const OPTIONS: { kind: EvidenceKind; help: string; submit: string }[] = [
  {
    kind: 'photo',
    help: 'A photo kept as visual evidence of the visit or the business. Nothing is read from it.',
    submit: 'Upload photo',
  },
  {
    kind: 'document',
    help: 'A receipt, an invoice or a handwritten sales notebook. Its data is read automatically; you then review and confirm it before the manager sees it.',
    submit: 'Upload and read data',
  },
]

export function EvidencePage() {
  const navigate = useNavigate()
  const canWrite = useCanWriteEvidence()
  const upload = useUploadEvidence()
  const [client, setClient] = useState('')
  const [kind, setKind] = useState<EvidenceKind | ''>('')
  const list = useEvidenceList({ client_code: client.trim() || undefined, kind: kind || undefined })
  return (
    <>
      <PageHeader title="Evidence" description="Photos and business documents uploaded per client.">
        <Link
          className="text-sm font-medium underline-offset-4 hover:underline"
          to="/evidence/summary"
        >
          Manager summary
        </Link>
      </PageHeader>
      {canWrite ? (
        <Card>
          <CardHeader>
            <CardTitle>Upload</CardTitle>
          </CardHeader>
          <CardContent>
            <Tabs defaultValue="photo">
              <TabsList>
                {OPTIONS.map((o) => (
                  <TabsTrigger key={o.kind} value={o.kind}>
                    {KIND_LABELS[o.kind]}
                  </TabsTrigger>
                ))}
              </TabsList>
              {OPTIONS.map((o) => (
                <TabsContent key={o.kind} value={o.kind} className="space-y-3 pt-2">
                  <p className="text-sm text-muted-foreground">{o.help}</p>
                  <EvidenceUploadForm
                    kind={o.kind}
                    submitLabel={o.submit}
                    error={errorMessage(upload.error)}
                    onSubmit={async ({ file, client_code, description }) => {
                      const created = await upload
                        .mutateAsync({ kind: o.kind, file, client_code, description })
                        .catch(() => undefined)
                      if (created) await navigate(`/evidence/${created.id}`)
                    }}
                  />
                </TabsContent>
              ))}
            </Tabs>
          </CardContent>
        </Card>
      ) : null}
      <div className="flex flex-wrap items-end gap-3">
        <div className="space-y-1.5">
          <Label htmlFor="evidence-filter-client">Client code</Label>
          <Input
            id="evidence-filter-client"
            value={client}
            onChange={(event) => setClient(event.target.value)}
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="evidence-filter-kind">Type</Label>
          <NativeSelect
            id="evidence-filter-kind"
            value={kind}
            onChange={(event) => setKind(event.target.value as EvidenceKind | '')}
          >
            <option value="">All</option>
            {OPTIONS.map((o) => (
              <option key={o.kind} value={o.kind}>
                {KIND_LABELS[o.kind]}
              </option>
            ))}
          </NativeSelect>
        </div>
      </div>
      <QueryState isPending={list.isPending} error={list.error} />
      {list.data ? <EvidenceList items={list.data} /> : null}
    </>
  )
}
