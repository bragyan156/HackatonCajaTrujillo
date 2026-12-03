import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { jobKeys } from '@/features/job/hooks/job-keys'
import { listExtractions, startExtraction } from '../api/extraction-api'

export const extractionKeys = {
  all: ['extractions'] as const,
  list: () => [...extractionKeys.all, 'list'] as const,
}

export function useExtractions() {
  return useQuery({ queryKey: extractionKeys.list(), queryFn: listExtractions })
}

export function useStartExtraction() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: startExtraction,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: extractionKeys.all })
      await queryClient.invalidateQueries({ queryKey: jobKeys.all })
    },
  })
}
