import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@repo/ui'
import { Link } from 'react-router'
import { formatDate } from '@/lib/format'
import type { Dataset } from '../types'

export function DatasetList({ datasets }: { datasets: Dataset[] }) {
  if (datasets.length === 0)
    return <p className="text-sm text-muted-foreground">No datasets yet.</p>
  return (
    <Table aria-label="Datasets">
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Description</TableHead>
          <TableHead>Latest version</TableHead>
          <TableHead>Created</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {datasets.map((dataset) => (
          <TableRow key={dataset.id}>
            <TableCell>
              <Link
                className="font-medium text-primary hover:underline"
                to={`/datasets/${dataset.id}`}
              >
                {dataset.name}
              </Link>
            </TableCell>
            <TableCell>{dataset.description ?? '-'}</TableCell>
            <TableCell>{dataset.latest_version ? `v${dataset.latest_version}` : '-'}</TableCell>
            <TableCell>{formatDate(dataset.created_at)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
