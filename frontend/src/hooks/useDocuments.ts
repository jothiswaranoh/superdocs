import { useQuery } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { DocumentListResponse } from '../types';

export function useDocuments() {
  return useQuery<DocumentListResponse>({
    queryKey: ['documents'],
    queryFn: () => apiService.getDocuments(),
    staleTime: 60000,
  });
}
