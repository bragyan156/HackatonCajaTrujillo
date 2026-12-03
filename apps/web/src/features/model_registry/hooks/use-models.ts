import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { archiveVersion, listModels, promoteVersion } from '../api/model-api'

export const modelKeys = {
  all: ['models'] as const,
  list: () => [...modelKeys.all, 'list'] as const,
}

export function useModels() {
  return useQuery({ queryKey: modelKeys.list(), queryFn: listModels })
}

export function useChangeStage() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      modelId,
      version,
      action,
    }: {
      modelId: string
      version: number
      action: 'promote' | 'archive'
    }) =>
      action === 'promote' ? promoteVersion(modelId, version) : archiveVersion(modelId, version),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: modelKeys.all }),
  })
}
