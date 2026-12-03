import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@repo/ui'
import { Link } from 'react-router'
import { JobStatusBadge } from '@/features/job/components/job-status-badge'
import type { TrainingJob } from '../types'

export function TrainingJobsTable({ jobs }: { jobs: TrainingJob[] }) {
  if (jobs.length === 0)
    return <p className="text-sm text-muted-foreground">No training jobs yet.</p>
  return (
    <Table aria-label="Training jobs">
      <TableHeader>
        <TableRow>
          <TableHead>Algorithm</TableHead>
          <TableHead>Target</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Metrics</TableHead>
          <TableHead>Job</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {jobs.map((job) => (
          <TableRow key={job.id}>
            <TableCell>{job.algorithm}</TableCell>
            <TableCell>{job.target_column}</TableCell>
            <TableCell>
              <JobStatusBadge status={job.status} />
            </TableCell>
            <TableCell>{job.metrics ? JSON.stringify(job.metrics) : '-'}</TableCell>
            <TableCell>
              {job.job_id ? (
                <Link className="text-primary hover:underline" to={`/jobs/${job.job_id}`}>
                  View job
                </Link>
              ) : (
                '-'
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
