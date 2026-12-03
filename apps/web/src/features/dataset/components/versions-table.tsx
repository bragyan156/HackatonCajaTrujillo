import {
  Badge,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  Button,
} from '@repo/ui'
import { formatDate } from '@/lib/format'
import type { DatasetVersion } from '../types'

interface Props {
  versions: DatasetVersion[]
  selectedId?: string | undefined
  onSelect?: ((version: DatasetVersion) => void) | undefined
}

export function VersionsTable({ versions, selectedId, onSelect }: Props) {
  if (versions.length === 0)
    return <p className="text-sm text-muted-foreground">No versions yet. Upload a CSV.</p>
  return (
    <Table aria-label="Versions">
      <TableHeader>
        <TableRow>
          <TableHead>Version</TableHead>
          <TableHead>Stage</TableHead>
          <TableHead>Rows</TableHead>
          <TableHead>Columns</TableHead>
          <TableHead>Checksum</TableHead>
          <TableHead>Created</TableHead>
          <TableHead />
        </TableRow>
      </TableHeader>
      <TableBody>
        {versions.map((version) => (
          <TableRow
            key={version.id}
            data-state={version.id === selectedId ? 'selected' : undefined}
          >
            <TableCell>{`v${version.version}`}</TableCell>
            <TableCell>
              <Badge variant="secondary">{version.stage}</Badge>
            </TableCell>
            <TableCell>{version.row_count}</TableCell>
            <TableCell>{version.schema_snapshot.columns.length}</TableCell>
            <TableCell title={version.checksum}>{version.checksum.slice(0, 8)}</TableCell>
            <TableCell>{formatDate(version.created_at)}</TableCell>
            <TableCell>
              {onSelect ? (
                <Button size="sm" variant="outline" onClick={() => onSelect(version)}>
                  Preview
                </Button>
              ) : null}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
