import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  createDataset,
  createUpload,
  createVersion,
  diffVersions,
  getDataset,
  listDatasets,
  previewVersion,
  putToSignedUrl,
} from '../api/dataset-api'
import { datasetKeys } from './dataset-keys'

export function useDatasets() {
  return useQuery({ queryKey: datasetKeys.list(), queryFn: listDatasets })
}

export function useDataset(datasetId: string | undefined) {
  return useQuery({
    queryKey: datasetKeys.detail(datasetId ?? ''),
    queryFn: () => getDataset(datasetId as string),
    enabled: Boolean(datasetId),
  })
}

export function useCreateDataset() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createDataset,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: datasetKeys.all }),
  })
}

export function useVersionPreview(datasetId: string, versionId: string | undefined, limit = 50) {
  return useQuery({
    queryKey: datasetKeys.preview(datasetId, versionId ?? '', limit),
    queryFn: () => previewVersion(datasetId, versionId as string, limit),
    enabled: Boolean(versionId),
  })
}

export function useVersionDiff(
  datasetId: string,
  fromId: string | undefined,
  toId: string | undefined,
) {
  return useQuery({
    queryKey: datasetKeys.diff(datasetId, fromId ?? '', toId ?? ''),
    queryFn: () => diffVersions(datasetId, fromId as string, toId as string),
    enabled: Boolean(fromId && toId && fromId !== toId),
  })
}

/** signed URL -> PUT file -> register version -> invalidate. */
export function useUploadCsv(datasetId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (file: File) => {
      const upload = await createUpload(datasetId, file.name)
      await putToSignedUrl(upload.signed_url, file)
      return createVersion(datasetId, upload.path)
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: datasetKeys.all }),
  })
}
