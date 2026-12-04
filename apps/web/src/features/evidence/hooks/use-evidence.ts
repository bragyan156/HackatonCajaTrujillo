import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  confirmEvidence,
  correctExtraction,
  createEvidence,
  createEvidenceUpload,
  getEvidence,
  getEvidenceImageUrl,
  getEvidenceSummary,
  listEvidence,
  putImage,
} from '../api/evidence-api'
import {
  type EvidenceFilters,
  type EvidenceKind,
  type ExtractedDataIn,
  isExtractionPending,
} from '../types'
import { evidenceKeys } from './evidence-keys'

export const EVIDENCE_POLL_INTERVAL_MS = 2000
/** Signed image URLs live 10 minutes; refresh them before they expire. */
const IMAGE_URL_STALE_MS = 8 * 60 * 1000

/** Keeps the previous rows on screen while a new filter loads. */
export function useEvidenceList(filters: EvidenceFilters = {}) {
  return useQuery({
    queryKey: evidenceKeys.list(filters),
    queryFn: () => listEvidence(filters),
    placeholderData: keepPreviousData,
  })
}

/** Polls while a document is still queued or being extracted. */
export function useEvidence(
  evidenceId: string | undefined,
  { intervalMs = EVIDENCE_POLL_INTERVAL_MS } = {},
) {
  return useQuery({
    queryKey: evidenceKeys.detail(evidenceId ?? ''),
    queryFn: () => getEvidence(evidenceId as string),
    enabled: Boolean(evidenceId),
    refetchInterval: (query) =>
      isExtractionPending(query.state.data?.status) ? intervalMs : false,
  })
}

export function useEvidenceImageUrl(evidenceId: string | undefined) {
  return useQuery({
    queryKey: evidenceKeys.image(evidenceId ?? ''),
    queryFn: () => getEvidenceImageUrl(evidenceId as string),
    enabled: Boolean(evidenceId),
    staleTime: IMAGE_URL_STALE_MS,
    refetchInterval: IMAGE_URL_STALE_MS,
  })
}

export interface UploadEvidenceInput {
  kind: EvidenceKind
  file: File
  client_code: string
  description?: string | undefined
}

/** signed URL -> PUT image -> register as photo or document -> invalidate. */
export function useUploadEvidence() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ kind, file, client_code, description }: UploadEvidenceInput) => {
      const upload = await createEvidenceUpload(file.name)
      await putImage(upload.signed_url, file)
      return createEvidence(kind, { storage_path: upload.path, client_code, description })
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: evidenceKeys.all }),
  })
}

export function useCorrectExtraction(evidenceId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: ExtractedDataIn) => correctExtraction(evidenceId, body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: evidenceKeys.all }),
  })
}

export function useConfirmEvidence(evidenceId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => confirmEvidence(evidenceId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: evidenceKeys.all }),
  })
}

export function useEvidenceSummary(clientCode = '') {
  return useQuery({
    queryKey: evidenceKeys.summary(clientCode),
    queryFn: () => getEvidenceSummary(clientCode || undefined),
    placeholderData: keepPreviousData,
  })
}
