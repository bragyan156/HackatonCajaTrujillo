import { Card, CardContent, CardHeader, CardTitle } from '@repo/ui'
import { SourceForm } from '@/features/source/components/source-form'
import { SourceList } from '@/features/source/components/source-list'
import { useCreateSource, useSources } from '@/features/source/hooks/use-sources'
import { errorMessage } from '@/lib/errors'
import { parseJsonObject } from '@/lib/json'
import { PageHeader, QueryState } from './page-header'

export function SourcesPage() {
  const sources = useSources()
  const create = useCreateSource()
  return (
    <>
      <PageHeader title="Sources" description="Registered data sources." />
      <Card>
        <CardHeader>
          <CardTitle>New source</CardTitle>
        </CardHeader>
        <CardContent>
          <SourceForm
            error={errorMessage(create.error)}
            onSubmit={async (values) => {
              await create
                .mutateAsync({
                  name: values.name,
                  type: values.type,
                  config: parseJsonObject(values.config),
                  ...(values.credentials.trim()
                    ? { credentials: parseJsonObject(values.credentials) }
                    : {}),
                })
                .catch(() => undefined)
            }}
          />
        </CardContent>
      </Card>
      <QueryState isPending={sources.isPending} error={sources.error} />
      {sources.data ? <SourceList sources={sources.data} /> : null}
    </>
  )
}
