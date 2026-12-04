import { ApiError, unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type {
  Evidence,
  EvidenceFilters,
  EvidenceKind,
  EvidenceSummary,
  ExtractedDataIn,
  UploadUrl,
} from '../types'

export interface EvidenceCreate {
  storage_path: string
  client_code: string
  description?: string | undefined
}

export async function createEvidenceUpload(filename: string): Promise<UploadUrl> {
  return unwrap(await api.POST('/api/v1/evidence/uploads', { body: { filename } }))
}

/** Uploads the image straight to the signed URL issued by the API. */
export async function putImage(signedUrl: string, file: File): Promise<void> {
  const response = await fetch(signedUrl, {
    method: 'PUT',
    body: file,
    headers: { 'content-type': file.type || 'application/octet-stream' },
  })
  if (!response.ok) throw new ApiError('upload_failed', 'The image upload failed', response.status)
}

/** Option 1 (`photo`) stores the image; option 2 (`document`) queues the data extraction. */
export async function createEvidence(kind: EvidenceKind, body: EvidenceCreate): Promise<Evidence> {
  const payload = {
    storage_path: body.storage_path,
    client_code: body.client_code,
    ...(body.description ? { description: body.description } : {}),
  }
  return kind === 'photo'
    ? unwrap(await api.POST('/api/v1/evidence/photos', { body: payload }))
    : unwrap(await api.POST('/api/v1/evidence/documents', { body: payload }))
}

export async function listEvidence(filters: EvidenceFilters = {}): Promise<Evidence[]> {
  const query = {
    ...(filters.client_code ? { client_code: filters.client_code } : {}),
    ...(filters.kind ? { kind: filters.kind } : {}),
  }
  return unwrap(await api.GET('/api/v1/evidence', { params: { query } }))
}

export async function getEvidence(evidenceId: string): Promise<Evidence> {
  return unwrap(
    await api.GET('/api/v1/evidence/{evidence_id}', {
      params: { path: { evidence_id: evidenceId } },
    }),
  )
}

export async function getEvidenceImageUrl(evidenceId: string): Promise<string> {
  const data = unwrap(
    await api.GET('/api/v1/evidence/{evidence_id}/image-url', {
      params: { path: { evidence_id: evidenceId } },
    }),
  )
  return data.url
}

export async function correctExtraction(
  evidenceId: string,
  body: ExtractedDataIn,
): Promise<Evidence> {
  return unwrap(
    await api.PUT('/api/v1/evidence/{evidence_id}/extraction', {
      params: { path: { evidence_id: evidenceId } },
      body,
    }),
  )
}

export async function confirmEvidence(evidenceId: string): Promise<Evidence> {
  return unwrap(
    await api.POST('/api/v1/evidence/{evidence_id}/confirm', {
      params: { path: { evidence_id: evidenceId } },
    }),
  )
}

export async function getEvidenceSummary(clientCode?: string): Promise<EvidenceSummary> {
  const query = clientCode ? { client_code: clientCode } : {}
  return unwrap(await api.GET('/api/v1/evidence/summary', { params: { query } }))
}
