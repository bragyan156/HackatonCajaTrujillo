import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow, Progress } from '@repo/ui'
import { Link } from 'react-router'
import { formatDate } from '@/lib/format'
import type { Job } from '../types'
import { JobStatusBadge } from './job-status-badge'

export function JobsTable({ jobs }: { jobs: Job[] }) {
  if (jobs.length === 0) return <p className="text-sm text-muted-foreground">No jobs yet.</p>
  return (
    <Table aria-label="Jobs">
      <TableHeader>
        <TableRow>
          <TableHead>Job</TableHead>
          <TableHead>Type</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="w-40">Progress</TableHead>
          <TableHead>Created</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {jobs.map((job) => (
          <TableRow key={job.id}>
            <TableCell>
              <Link
                className="text-primary underline-offset-4 hover:underline"
                to={`/jobs/${job.id}`}
              >
                {job.id.slice(0, 8)}
              </Link>
            </TableCell>
            <TableCell>{job.type}</TableCell>
            <TableCell>
              <JobStatusBadge status={job.status} />
            </TableCell>
            <TableCell>
              <Progress value={job.progress} />
            </TableCell>
            <TableCell>{formatDate(job.created_at)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
