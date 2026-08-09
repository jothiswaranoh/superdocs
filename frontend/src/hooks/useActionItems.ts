import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { ExtractActionItemsResponse } from '../types';

export function useActionItems() {
  const queryClient = useQueryClient();

  return useMutation<ExtractActionItemsResponse, Error, string[] | undefined>({
    mutationFn: (docIds?: string[]) => apiService.extractActionItems(docIds),
    onSuccess: () => {
      // Invalidate documents query cache so extracted action items render in UI
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}
