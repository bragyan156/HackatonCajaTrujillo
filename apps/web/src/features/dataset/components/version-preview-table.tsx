import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@repo/ui'
import type { VersionPreview } from '../types'

export function VersionPreviewTable({ preview }: { preview: VersionPreview }) {
  return (
    <Table aria-label="Preview">
      <TableHeader>
        <TableRow>
          {preview.columns.map((column) => (
            <TableHead key={column}>{column}</TableHead>
          ))}
        </TableRow>
      </TableHeader>
      <TableBody>
        {preview.rows.map((row, index) => (
          <TableRow key={index}>
            {preview.columns.map((column) => (
              <TableCell key={column}>{String(row[column] ?? '')}</TableCell>
            ))}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
