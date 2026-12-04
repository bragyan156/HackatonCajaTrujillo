import { z } from 'zod'
import { DOCUMENT_TYPES, type Evidence, type ExtractedDataIn, MOVEMENTS } from '../types'

const MONEY = /^\d+(\.\d{1,2})?$/
const DAY = /^\d{4}-\d{2}-\d{2}$/

export const uploadEvidenceSchema = z.object({
  client_code: z
    .string()
    .trim()
    .min(1, 'Indica el código de cliente')
    .max(64, 'El código de cliente admite hasta 64 caracteres'),
  description: z.string().trim().max(1000, 'La descripción admite hasta 1000 caracteres'),
})
export type UploadEvidenceValues = z.infer<typeof uploadEvidenceSchema>

const optionalDay = z.string().refine((v) => v === '' || DAY.test(v), 'Usa el formato AAAA-MM-DD')
const optionalMoney = z
  .string()
  .trim()
  .refine((v) => v === '' || MONEY.test(v), 'Ingresa un monto como 12.50')

export const entrySchema = z.object({
  description: z.string().trim().max(500, 'La descripción admite hasta 500 caracteres'),
  amount: z.string().trim().regex(MONEY, 'Ingresa un monto como 12.50'),
  movement: z.enum(MOVEMENTS),
  entry_date: optionalDay,
  /** Not edited in the form, carried through so a correction does not drop it. */
  quantity: z.string(),
  unit_price: z.string(),
})

export const reviewSchema = z.object({
  document_type: z.enum(DOCUMENT_TYPES),
  document_date: optionalDay,
  currency: z
    .string()
    .trim()
    .regex(/^[A-Za-z]{3}$/, 'Usa un código de tres letras, como PEN'),
  total: optionalMoney,
  entries: z.array(entrySchema).max(500, 'Máximo 500 líneas'),
})
export type ReviewValues = z.infer<typeof reviewSchema>
export type EntryValues = z.infer<typeof entrySchema>

const text = (value: number | null | undefined) => (value == null ? '' : String(value))
const blankToNull = (value: string) => (value.trim() === '' ? null : value.trim())

export const EMPTY_ENTRY: EntryValues = {
  description: '',
  amount: '',
  movement: 'income',
  entry_date: '',
  quantity: '',
  unit_price: '',
}

/** Form values from the extracted data (or an empty document when extraction failed). */
export function toReviewValues(item: Evidence): ReviewValues {
  const data = item.extraction
  return {
    document_type: data?.document_type ?? 'other',
    document_date: data?.document_date ?? '',
    currency: data?.currency ?? 'PEN',
    total: data?.total == null ? '' : data.total.toFixed(2),
    entries: (data?.entries ?? []).map((e) => ({
      description: e.description,
      amount: e.amount.toFixed(2),
      movement: e.movement,
      entry_date: e.entry_date ?? '',
      quantity: text(e.quantity),
      unit_price: text(e.unit_price),
    })),
  }
}

/** The request body of the correction. Warnings are kept so the reviewer's context stays. */
export function toExtractedDataIn(values: ReviewValues, warnings: string[]): ExtractedDataIn {
  return {
    document_type: values.document_type,
    document_date: blankToNull(values.document_date),
    currency: values.currency.trim().toUpperCase(),
    total: blankToNull(values.total),
    confidence: 'high',
    warnings,
    entries: values.entries.map((e) => ({
      description: e.description.trim(),
      amount: e.amount.trim(),
      movement: e.movement,
      entry_date: blankToNull(e.entry_date),
      quantity: blankToNull(e.quantity),
      unit_price: blankToNull(e.unit_price),
    })),
  }
}
