import { apiFetch } from '@/lib/api/client'

export interface EvidenceEntryOut {
  description: string
  amount: string
  movement: 'income' | 'expense'
  entry_date: string | null
}

export interface ExtractedDataOut {
  document_type: 'receipt' | 'invoice' | 'sales_notebook' | 'other'
  document_date: string | null
  currency: string
  total: string | null
  confidence: 'high' | 'medium' | 'low'
  warnings: string[]
  entries: EvidenceEntryOut[]
}

export interface EvidenceOut {
  id: string
  client_code: string
  kind: 'photo' | 'document'
  status: 'stored' | 'queued' | 'extracting' | 'needs_review' | 'failed' | 'confirmed'
  storage_path: string
  description: string | null
  job_id: string | null
  extracted_data: ExtractedDataOut | null
  confirmed_data: ExtractedDataOut | null
  error: string | null
  created_at: string
}

export const evidenceApi = {
  list: (clientCode?: string) =>
    apiFetch<EvidenceOut[]>(
      clientCode ? `/api/v1/evidence?client_code=${encodeURIComponent(clientCode)}` : '/api/v1/evidence',
    ),
  requestUploadUrl: (filename: string) =>
    apiFetch<{ upload_url: string; storage_path: string }>('/api/v1/evidence/uploads', {
      method: 'POST',
      body: JSON.stringify({ filename }),
    }),
  uploadToSignedUrl: async (uploadUrl: string, file: File) => {
    const res = await fetch(uploadUrl, {
      method: 'PUT',
      headers: { 'Content-Type': file.type || 'application/octet-stream' },
      body: file,
    })
    if (!res.ok) throw new Error(`No se pudo subir la imagen (${res.status})`)
  },
  createDocumentOcr: (storage_path: string, client_code: string, description?: string) =>
    apiFetch<EvidenceOut>('/api/v1/evidence/documents', {
      method: 'POST',
      body: JSON.stringify({ storage_path, client_code, description }),
    }),
  createPhoto: (storage_path: string, client_code: string, description?: string) =>
    apiFetch<EvidenceOut>('/api/v1/evidence/photos', {
      method: 'POST',
      body: JSON.stringify({ storage_path, client_code, description }),
    }),
  confirm: (evidenceId: string, data: ExtractedDataOut) =>
    apiFetch<EvidenceOut>(`/api/v1/evidence/${evidenceId}/confirm`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
}
