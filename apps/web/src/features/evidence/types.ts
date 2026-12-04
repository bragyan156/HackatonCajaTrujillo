import type { components } from '@repo/api-client'

type S = components['schemas']

export type Evidence = S['EvidenceOut']
export type EvidenceKind = Evidence['kind']
export type EvidenceStatus = Evidence['status']
export type ExtractedData = S['ExtractedDataOut']
export type ExtractedDataIn = S['ExtractedDataIn']
export type EntryLine = S['EntryLineOut']
export type EvidenceSummary = S['EvidenceSummaryOut']
export type DocumentType = ExtractedData['document_type']
export type Movement = EntryLine['movement']
export type UploadUrl = S['UploadUrlOut']

export const MAX_IMAGE_BYTES = 10 * 1024 * 1024
export const IMAGE_ACCEPT = '.jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp'

export const DOCUMENT_TYPES: readonly DocumentType[] = [
  'receipt',
  'invoice',
  'sales_notebook',
  'other',
]
export const MOVEMENTS: readonly Movement[] = ['income', 'expense']

export const KIND_LABELS: Record<EvidenceKind, string> = {
  photo: 'Visual evidence',
  document: 'Document with data',
}

export const STATUS_LABELS: Record<EvidenceStatus, string> = {
  stored: 'Stored',
  queued: 'Queued',
  extracting: 'Extracting',
  needs_review: 'Needs review',
  failed: 'Extraction failed',
  confirmed: 'Confirmed',
}

export const DOCUMENT_TYPE_LABELS: Record<DocumentType, string> = {
  receipt: 'Receipt',
  invoice: 'Invoice',
  sales_notebook: 'Sales notebook',
  other: 'Other',
}

export const MOVEMENT_LABELS: Record<Movement, string> = {
  income: 'Income',
  expense: 'Expense',
}

/** Statuses during which the detail view keeps polling for the extraction result. */
export function isExtractionPending(status: EvidenceStatus | undefined): boolean {
  return status === 'queued' || status === 'extracting'
}

/** A document whose data an advisor can still correct and confirm. */
export function isReviewable(item: Evidence): boolean {
  return item.kind === 'document' && (item.status === 'needs_review' || item.status === 'failed')
}

export interface EvidenceFilters {
  client_code?: string | undefined
  kind?: EvidenceKind | undefined
}
