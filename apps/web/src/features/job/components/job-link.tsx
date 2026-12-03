import { Alert, AlertDescription } from '@repo/ui'
import { Link } from 'react-router'

/** Shown after a 202 response: points the user at the job that was enqueued. */
export function JobAcceptedNotice({ jobId }: { jobId: string }) {
  return (
    <Alert>
      <AlertDescription>
        Job accepted.{' '}
        <Link className="font-medium underline" to={`/jobs/${jobId}`}>
          Follow job {jobId.slice(0, 8)}
        </Link>
      </AlertDescription>
    </Alert>
  )
}
