import { CheckCircleIcon } from '@phosphor-icons/react'
import { Link } from 'react-router'

/** Shown after a 202 response: points the user at the job that was enqueued. */
export function JobAcceptedNotice({ jobId }: { jobId: string }) {
  return (
    <p role="status" className="flex items-center gap-2 border border-bajo px-3 py-2 text-dato text-bajo">
      <CheckCircleIcon className="size-4 shrink-0" aria-hidden />
      <span>
        Tarea aceptada.{' '}
        <Link className="font-medium text-white underline" to={`/jobs/${jobId}`}>
          Seguir tarea {jobId.slice(0, 8)}
        </Link>
      </span>
    </p>
  )
}
