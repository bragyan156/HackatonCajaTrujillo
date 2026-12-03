import { zodResolver } from '@hookform/resolvers/zod'
import {
  Alert,
  AlertDescription,
  Button,
  Input,
  Label,
  NativeSelect,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@repo/ui'
import { Plus, Trash2 } from 'lucide-react'
import { useFieldArray, useForm } from 'react-hook-form'
import {
  EMPTY_ENTRY,
  type ReviewValues,
  reviewSchema,
  toReviewValues,
} from '../schemas/evidence-schema'
import {
  DOCUMENT_TYPE_LABELS,
  DOCUMENT_TYPES,
  type Evidence,
  MOVEMENT_LABELS,
  MOVEMENTS,
} from '../types'

interface Props {
  evidence: Evidence
  onSubmit: (values: ReviewValues) => Promise<unknown> | void
  error?: string | undefined
}

/** The advisor checks every line read from the image and fixes what was misread. */
export function ExtractionReviewForm({ evidence, onSubmit, error }: Props) {
  const {
    register,
    control,
    handleSubmit,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<ReviewValues>({
    resolver: zodResolver(reviewSchema),
    defaultValues: toReviewValues(evidence),
  })
  const { fields, append, remove } = useFieldArray({ control, name: 'entries' })
  const warnings = evidence.extraction?.warnings ?? []
  return (
    <form className="space-y-4" noValidate onSubmit={handleSubmit(onSubmit)}>
      {warnings.length > 0 ? (
        <Alert>
          <AlertDescription>
            <p className="font-medium">Check these points before confirming:</p>
            <ul className="list-disc pl-5">
              {warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      ) : null}
      <div className="grid gap-3 sm:grid-cols-4">
        <div className="space-y-1.5">
          <Label htmlFor="review-type">Document type</Label>
          <NativeSelect id="review-type" {...register('document_type')}>
            {DOCUMENT_TYPES.map((type) => (
              <option key={type} value={type}>
                {DOCUMENT_TYPE_LABELS[type]}
              </option>
            ))}
          </NativeSelect>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="review-date">Document date</Label>
          <Input id="review-date" type="date" {...register('document_date')} />
          {errors.document_date ? (
            <p className="text-sm text-destructive">{errors.document_date.message}</p>
          ) : null}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="review-currency">Currency</Label>
          <Input id="review-currency" maxLength={3} {...register('currency')} />
          {errors.currency ? (
            <p className="text-sm text-destructive">{errors.currency.message}</p>
          ) : null}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="review-total">Total on the document</Label>
          <Input id="review-total" inputMode="decimal" {...register('total')} />
          {errors.total ? <p className="text-sm text-destructive">{errors.total.message}</p> : null}
        </div>
      </div>
      <Table aria-label="Lines">
        <TableHeader>
          <TableRow>
            <TableHead>Description</TableHead>
            <TableHead>Date</TableHead>
            <TableHead>Type</TableHead>
            <TableHead className="text-right">Amount</TableHead>
            <TableHead>
              <span className="sr-only">Remove</span>
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {fields.map((field, index) => {
            const lineErrors = errors.entries?.[index]
            return (
              <TableRow key={field.id}>
                <TableCell>
                  <Input
                    aria-label={`Line ${index + 1} description`}
                    {...register(`entries.${index}.description`)}
                  />
                </TableCell>
                <TableCell>
                  <Input
                    type="date"
                    aria-label={`Line ${index + 1} date`}
                    {...register(`entries.${index}.entry_date`)}
                  />
                </TableCell>
                <TableCell>
                  <NativeSelect
                    aria-label={`Line ${index + 1} type`}
                    {...register(`entries.${index}.movement`)}
                  >
                    {MOVEMENTS.map((movement) => (
                      <option key={movement} value={movement}>
                        {MOVEMENT_LABELS[movement]}
                      </option>
                    ))}
                  </NativeSelect>
                </TableCell>
                <TableCell>
                  <Input
                    className="text-right"
                    inputMode="decimal"
                    aria-label={`Line ${index + 1} amount`}
                    aria-invalid={Boolean(lineErrors?.amount)}
                    {...register(`entries.${index}.amount`)}
                  />
                  {lineErrors?.amount ? (
                    <p className="text-sm text-destructive">{lineErrors.amount.message}</p>
                  ) : null}
                </TableCell>
                <TableCell>
                  <Button
                    type="button"
                    size="icon"
                    variant="ghost"
                    aria-label={`Remove line ${index + 1}`}
                    onClick={() => remove(index)}
                  >
                    <Trash2 className="size-4" />
                  </Button>
                </TableCell>
              </TableRow>
            )
          })}
        </TableBody>
      </Table>
      <div className="flex flex-wrap items-center gap-3">
        <Button type="button" variant="outline" onClick={() => append({ ...EMPTY_ENTRY })}>
          <Plus className="size-4" /> Add line
        </Button>
        <Button type="submit" disabled={isSubmitting || !isDirty}>
          {isSubmitting ? 'Saving...' : 'Save corrections'}
        </Button>
      </div>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
    </form>
  )
}
