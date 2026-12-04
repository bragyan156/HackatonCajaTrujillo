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
  photo: 'Foto del negocio',
  document: 'Documento con datos',
}

export const STATUS_LABELS: Record<EvidenceStatus, string> = {
  stored: 'Guardada',
  queued: 'En cola',
  extracting: 'Leyendo datos',
  needs_review: 'Por revisar',
  failed: 'Lectura fallida',
  confirmed: 'Confirmada',
}

export const DOCUMENT_TYPE_LABELS: Record<DocumentType, string> = {
  receipt: 'Boleta',
  invoice: 'Factura',
  sales_notebook: 'Cuaderno de ventas',
  other: 'Otro',
}

export const MOVEMENT_LABELS: Record<Movement, string> = {
  income: 'Ingreso',
  expense: 'Gasto',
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
