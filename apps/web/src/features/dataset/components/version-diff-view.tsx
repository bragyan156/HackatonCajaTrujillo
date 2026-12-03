import { Badge, Label, NativeSelect } from '@repo/ui'
import type { DatasetVersion, VersionDiff } from '../types'

interface Props {
  versions: DatasetVersion[]
  fromId: string
  toId: string
  onChange: (fromId: string, toId: string) => void
  diff?: VersionDiff | undefined
  loading?: boolean
}

export function VersionDiffView({ versions, fromId, toId, onChange, diff, loading }: Props) {
  const options = versions.map((v) => <option key={v.id} value={v.id}>{`v${v.version}`}</option>)
  return (
    <div className="space-y-4">
      <div className="grid max-w-md grid-cols-2 gap-3">
        <div className="space-y-1.5">
          <Label htmlFor="diff-from">From version</Label>
          <NativeSelect
            id="diff-from"
            value={fromId}
            onChange={(e) => onChange(e.target.value, toId)}
          >
            <option value="">Select...</option>
            {options}
          </NativeSelect>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="diff-to">To version</Label>
          <NativeSelect
            id="diff-to"
            value={toId}
            onChange={(e) => onChange(fromId, e.target.value)}
          >
            <option value="">Select...</option>
            {options}
          </NativeSelect>
        </div>
      </div>
      {loading ? <p className="text-sm text-muted-foreground">Computing diff...</p> : null}
      {diff ? (
        <ul className="space-y-1 text-sm">
          <li>
            Row count change:{' '}
            <strong>
              {diff.row_count_delta >= 0 ? '+' : ''}
              {diff.row_count_delta}
            </strong>
          </li>
          {diff.added_columns.map((c) => (
            <li key={`a-${c.name}`}>
              <Badge variant="success">added</Badge> {c.name} ({c.dtype})
            </li>
          ))}
          {diff.removed_columns.map((c) => (
            <li key={`r-${c.name}`}>
              <Badge variant="destructive">removed</Badge> {c.name} ({c.dtype})
            </li>
          ))}
          {diff.changed_columns.map((c) => (
            <li key={`c-${c.name}`}>
              <Badge variant="outline">changed</Badge> {c.name}: {c.from_dtype} to {c.to_dtype}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  )
}
