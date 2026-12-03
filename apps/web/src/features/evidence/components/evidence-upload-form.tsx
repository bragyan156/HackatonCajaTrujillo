import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, AlertDescription, Button, Input, Label, Textarea } from '@repo/ui'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { uploadEvidenceSchema, type UploadEvidenceValues } from '../schemas/evidence-schema'
import { type EvidenceKind, IMAGE_ACCEPT, MAX_IMAGE_BYTES } from '../types'

const IMAGE_NAME = /\.(jpe?g|png|webp)$/i

export interface UploadEvidenceSubmit extends UploadEvidenceValues {
  file: File
}

interface Props {
  kind: EvidenceKind
  submitLabel: string
  onSubmit: (values: UploadEvidenceSubmit) => Promise<unknown> | void
  pending?: boolean
  error?: string | undefined
}

/** Client code, optional description and one image (JPEG, PNG or WebP up to 10 MB). */
export function EvidenceUploadForm({ kind, submitLabel, onSubmit, pending = false, error }: Props) {
  const [file, setFile] = useState<File | null>(null)
  const [fileError, setFileError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<UploadEvidenceValues>({
    resolver: zodResolver(uploadEvidenceSchema),
    defaultValues: { client_code: '', description: '' },
  })
  const id = (name: string) => `evidence-${kind}-${name}`
  return (
    <form
      className="space-y-3"
      noValidate
      onSubmit={handleSubmit(async (values) => {
        if (!file) {
          setFileError('Choose an image')
          return
        }
        await onSubmit({ ...values, file })
        reset()
        setFile(null)
      })}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="space-y-1.5">
          <Label htmlFor={id('client')}>Client code</Label>
          <Input id={id('client')} {...register('client_code')} />
          {errors.client_code ? (
            <p className="text-sm text-destructive">{errors.client_code.message}</p>
          ) : null}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor={id('file')}>Image</Label>
          <Input
            id={id('file')}
            type="file"
            accept={IMAGE_ACCEPT}
            onChange={(event) => {
              const chosen = event.target.files?.[0] ?? null
              if (chosen && !IMAGE_NAME.test(chosen.name)) {
                setFile(null)
                setFileError('Only JPEG, PNG or WebP images')
              } else if (chosen && chosen.size > MAX_IMAGE_BYTES) {
                setFile(null)
                setFileError('The image must be 10 MB or smaller')
              } else {
                setFile(chosen)
                setFileError(null)
              }
            }}
          />
          {fileError ? <p className="text-sm text-destructive">{fileError}</p> : null}
        </div>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor={id('description')}>Description (optional)</Label>
        <Textarea id={id('description')} rows={2} {...register('description')} />
        {errors.description ? (
          <p className="text-sm text-destructive">{errors.description.message}</p>
        ) : null}
      </div>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      <Button type="submit" disabled={pending || isSubmitting}>
        {pending || isSubmitting ? 'Uploading...' : submitLabel}
      </Button>
    </form>
  )
}
