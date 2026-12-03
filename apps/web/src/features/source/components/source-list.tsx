import { Badge, Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@repo/ui'
import type { Source } from '../types'

export function SourceList({ sources }: { sources: Source[] }) {
  if (sources.length === 0) return <p className="text-sm text-muted-foreground">No sources yet.</p>
  return (
    <Table aria-label="Sources">
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Type</TableHead>
          <TableHead>Credentials</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {sources.map((source) => (
          <TableRow key={source.id}>
            <TableCell>{source.name}</TableCell>
            <TableCell>{source.type}</TableCell>
            <TableCell>
              <Badge variant={source.has_credentials ? 'default' : 'outline'}>
                {source.has_credentials ? 'stored' : 'none'}
              </Badge>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
