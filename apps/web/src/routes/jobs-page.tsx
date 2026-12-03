import { Label, NativeSelect } from '@repo/ui'
import { useState } from 'react'
import { JobsTable } from '@/features/job/components/jobs-table'
import { useJobs } from '@/features/job/hooks/use-job'
import { JOB_STATUSES, JOB_TYPES, type JobStatus, type JobType } from '@/features/job/types'
import { PageHeader, QueryState } from './page-header'

export function JobsPage() {
  const [type, setType] = useState<JobType | ''>('')
  const [status, setStatus] = useState<JobStatus | ''>('')
  const jobs = useJobs({ type: type || undefined, status: status || undefined })
  return (
    <>
      <PageHeader title="Jobs" description="Background work, refreshed automatically." />
      <div className="grid max-w-md grid-cols-2 gap-3">
        <div className="space-y-1.5">
          <Label htmlFor="jobs-type">Type</Label>
          <NativeSelect
            id="jobs-type"
            value={type}
            onChange={(e) => setType(e.target.value as JobType | '')}
          >
            <option value="">All</option>
            {JOB_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </NativeSelect>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="jobs-status">Status</Label>
          <NativeSelect
            id="jobs-status"
            value={status}
            onChange={(e) => setStatus(e.target.value as JobStatus | '')}
          >
            <option value="">All</option>
            {JOB_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </NativeSelect>
        </div>
      </div>
      <QueryState isPending={jobs.isPending} error={jobs.error} />
      {jobs.data ? <JobsTable jobs={jobs.data} /> : null}
    </>
  )
}
