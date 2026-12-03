import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { jobKeys } from '@/features/job/hooks/job-keys'
import { createPipeline, listPipelines, startCleaningRun } from '../api/cleaning-api'

export const cleaningKeys = {
  all: ['cleaning'] as const,
  pipelines: () => [...cleaningKeys.all, 'pipelines'] as const,
}

export function usePipelines() {
  return useQuery({ queryKey: cleaningKeys.pipelines(), queryFn: listPipelines })
}

export function useCreatePipeline() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createPipeline,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: cleaningKeys.all }),
  })
}

export function useStartCleaningRun() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: startCleaningRun,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: jobKeys.all }),
  })
}
