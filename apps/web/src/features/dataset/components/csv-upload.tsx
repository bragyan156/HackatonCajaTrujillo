import { Alert, AlertDescription, Button, Input, Label } from '@repo/ui'
import { useState } from 'react'

interface Props {
  onUpload: (file: File) => void
  pending?: boolean
  error?: string | undefined
}

export function CsvUpload({ onUpload, pending = false, error }: Props) {
  const [file, setFile] = useState<File | null>(null)
  return (
    <form
      className="flex flex-wrap items-end gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        if (file) onUpload(file)
      }}
    >
      <div className="space-y-1.5">
        <Label htmlFor="csv-file">CSV file</Label>
        <Input
          id="csv-file"
          type="file"
          accept=".csv,text/csv"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
      </div>
      <Button type="submit" disabled={!file || pending}>
        {pending ? 'Uploading...' : 'Upload CSV'}
      </Button>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
    </form>
  )
}
