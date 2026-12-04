import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@repo/ui'
import { Link } from 'react-router'
import { formatDate } from '@/lib/format'
import { type Evidence, KIND_LABELS } from '../types'
import { EvidenceStatusBadge } from './evidence-status-badge'

export function EvidenceList({ items }: { items: Evidence[] }) {
  if (items.length === 0) return <p className="text-sm text-muted-foreground">No evidence yet.</p>
  return (
    <Table aria-label="Evidence">
      <TableHeader>
        <TableRow>
          <TableHead>Client</TableHead>
          <TableHead>Type</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Description</TableHead>
          <TableHead>Uploaded</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((item) => (
          <TableRow key={item.id}>
            <TableCell>
              <Link
                className="font-medium underline-offset-4 hover:underline"
                to={`/evidence/${item.id}`}
              >
                {item.client_code}
              </Link>
            </TableCell>
            <TableCell>{KIND_LABELS[item.kind]}</TableCell>
            <TableCell>
              <EvidenceStatusBadge status={item.status} />
            </TableCell>
            <TableCell className="max-w-64 truncate">{item.description ?? '-'}</TableCell>
            <TableCell>{formatDate(item.created_at)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
