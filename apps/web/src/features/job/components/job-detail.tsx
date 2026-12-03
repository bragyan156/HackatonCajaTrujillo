import {
  Alert,
  AlertDescription,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Progress,
} from '@repo/ui'
import type { Job } from '../types'
import { JobStatusBadge } from './job-status-badge'

export function JobDetail({ job }: { job: Job }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          {job.type} job <JobStatusBadge status={job.status} />
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <Progress value={job.progress} aria-label="Job progress" />
        {job.error ? (
          <Alert variant="destructive">
            <AlertDescription>{job.error}</AlertDescription>
          </Alert>
        ) : null}
        <pre className="max-h-64 overflow-auto rounded-md bg-muted p-3 text-xs">
          {job.logs.length ? job.logs.join('\n') : 'No logs yet.'}
        </pre>
        {job.result ? (
          <pre className="max-h-64 overflow-auto rounded-md bg-muted p-3 text-xs">
            {JSON.stringify(job.result, null, 2)}
          </pre>
        ) : null}
      </CardContent>
    </Card>
  )
}
