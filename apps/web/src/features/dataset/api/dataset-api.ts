import { ApiError, unwrap } from '@repo/api-client'
import { api } from '@/lib/api-client'
import type {
  Dataset,
  DatasetCreate,
  DatasetDetail,
  DatasetVersion,
  UploadUrl,
  VersionDiff,
  VersionPreview,
} from '../types'

export async function listDatasets(): Promise<Dataset[]> {
  return unwrap(await api.GET('/api/v1/datasets'))
}

export async function createDataset(body: DatasetCreate): Promise<Dataset> {
  return unwrap(await api.POST('/api/v1/datasets', { body }))
}

export async function getDataset(datasetId: string): Promise<DatasetDetail> {
  return unwrap(
    await api.GET('/api/v1/datasets/{dataset_id}', { params: { path: { dataset_id: datasetId } } }),
  )
}

export async function listVersions(datasetId: string): Promise<DatasetVersion[]> {
  return unwrap(
    await api.GET('/api/v1/datasets/{dataset_id}/versions', {
      params: { path: { dataset_id: datasetId } },
    }),
  )
}

export async function createUpload(datasetId: string, filename: string): Promise<UploadUrl> {
  return unwrap(
    await api.POST('/api/v1/datasets/{dataset_id}/uploads', {
      params: { path: { dataset_id: datasetId } },
      body: { filename, content_type: 'text/csv' },
    }),
  )
}

/** Uploads the file straight to the signed URL issued by the API (no supabase-js storage). */
export async function putToSignedUrl(signedUrl: string, file: File): Promise<void> {
  const response = await fetch(signedUrl, {
    method: 'PUT',
    body: file,
    headers: { 'content-type': 'text/csv' },
  })
  if (!response.ok) throw new ApiError('upload_failed', 'The file upload failed', response.status)
}

export async function createVersion(
  datasetId: string,
  storagePath: string,
): Promise<DatasetVersion> {
  return unwrap(
    await api.POST('/api/v1/datasets/{dataset_id}/versions', {
      params: { path: { dataset_id: datasetId } },
      body: { storage_path: storagePath },
    }),
  )
}

export async function previewVersion(
  datasetId: string,
  versionId: string,
  limit = 50,
): Promise<VersionPreview> {
  return unwrap(
    await api.GET('/api/v1/datasets/{dataset_id}/versions/{version_id}/preview', {
      params: { path: { dataset_id: datasetId, version_id: versionId }, query: { limit } },
    }),
  )
}

export async function diffVersions(
  datasetId: string,
  fromId: string,
  toId: string,
): Promise<VersionDiff> {
  return unwrap(
    await api.GET('/api/v1/datasets/{dataset_id}/versions/diff', {
      params: {
        path: { dataset_id: datasetId },
        query: { from_version_id: fromId, to_version_id: toId },
      },
    }),
  )
}
