import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { jobKeys } from '@/features/job/hooks/job-keys'
import { listTrainingJobs, startTraining } from '../api/training-api'

export const trainingKeys = {
  all: ['training'] as const,
  list: () => [...trainingKeys.all, 'list'] as const,
}

export function useTrainingJobs() {
  return useQuery({ queryKey: trainingKeys.list(), queryFn: listTrainingJobs })
}

export function useStartTraining() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: startTraining,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: trainingKeys.all })
      await queryClient.invalidateQueries({ queryKey: jobKeys.all })
    },
  })
}
