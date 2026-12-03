import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@repo/ui'
import { Link } from 'react-router'
import { JobStatusBadge } from '@/features/job/components/job-status-badge'
import type { ExtractionRun } from '../types'

export function ExtractionRunsTable({ runs }: { runs: ExtractionRun[] }) {
  if (runs.length === 0)
    return <p className="text-sm text-muted-foreground">No extraction runs yet.</p>
  return (
    <Table aria-label="Extraction runs">
      <TableHeader>
        <TableRow>
          <TableHead>Run</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Rows</TableHead>
          <TableHead>Job</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {runs.map((run) => (
          <TableRow key={run.id}>
            <TableCell>{run.id.slice(0, 8)}</TableCell>
            <TableCell>
              <JobStatusBadge status={run.status} />
            </TableCell>
            <TableCell>{run.row_count ?? '-'}</TableCell>
            <TableCell>
              {run.job_id ? (
                <Link className="text-primary hover:underline" to={`/jobs/${run.job_id}`}>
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
