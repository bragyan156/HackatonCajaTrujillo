import { Card, CardContent, CardHeader, CardTitle } from '@repo/ui'
import type { DatasetVersion } from '../types'

function display(value: unknown): string {
  return typeof value === 'object' && value !== null ? JSON.stringify(value) : String(value)
}

export function QualityReportPanel({ version }: { version: DatasetVersion | undefined }) {
  const report = version?.quality_report
  return (
    <Card>
      <CardHeader>
        <CardTitle>Quality report{version ? ` (v${version.version})` : ''}</CardTitle>
      </CardHeader>
      <CardContent>
        {report && Object.keys(report).length > 0 ? (
          <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
            {Object.entries(report).map(([key, value]) => (
              <div key={key} className="contents">
                <dt className="font-medium">{key}</dt>
                <dd className="text-muted-foreground">{display(value)}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="text-sm text-muted-foreground">No quality report for this version.</p>
        )}
      </CardContent>
    </Card>
  )
}
