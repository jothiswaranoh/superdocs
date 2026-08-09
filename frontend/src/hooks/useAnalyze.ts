import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { AnalyzeResponse } from '../types';

export function useAnalyze() {
  const queryClient = useQueryClient();

  return useMutation<AnalyzeResponse, Error, void>({
    mutationFn: () => apiService.analyzeDocuments(),
    onSuccess: () => {
      // Invalidate documents query cache so newly assigned categories and confidence scores render
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}
