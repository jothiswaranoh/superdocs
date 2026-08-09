import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { SummarizeResponse } from '../types';

export function useSummarize() {
  const queryClient = useQueryClient();

  return useMutation<SummarizeResponse, Error, string[] | undefined>({
    mutationFn: (docIds?: string[]) => apiService.summarizeDocuments(docIds),
    onSuccess: () => {
      // Invalidate documents query cache so generated AI summaries render in UI
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}
