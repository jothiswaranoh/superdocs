import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { SuperdocsSummarizeResponse, SuperdocsActionItemsResponse } from '../types';

export function useSuperdocsSummarize() {
  const queryClient = useQueryClient();

  return useMutation<SuperdocsSummarizeResponse, Error, string[] | undefined>({
    mutationFn: (docIds?: string[]) => apiService.superdocsSummarize(docIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}

export function useSuperdocsActionItems() {
  const queryClient = useQueryClient();

  return useMutation<SuperdocsActionItemsResponse, Error, string[] | undefined>({
    mutationFn: (docIds?: string[]) => apiService.superdocsExtractActionItems(docIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}
