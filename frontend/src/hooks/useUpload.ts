import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { UploadResponse } from '../types';

interface UploadMutationParams {
  file: File;
  onProgress?: (percent: number) => void;
}

export function useUpload() {
  const queryClient = useQueryClient();

  return useMutation<UploadResponse, Error, UploadMutationParams>({
    mutationFn: ({ file, onProgress }: UploadMutationParams) =>
      apiService.uploadDocument(file, onProgress),
    onSuccess: () => {
      // Invalidate document library cache so newly uploaded files show up immediately
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });
}
