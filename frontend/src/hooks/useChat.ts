import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';

export function useChat() {
  const queryClient = useQueryClient();

  return useMutation<
    { success: boolean; session_id: string; message: { id: string; role: 'user' | 'assistant'; content: string; timestamp: string } },
    Error,
    string
  >({
    mutationFn: (message: string) => apiService.sendChatMessage(message),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chatHistory'] });
    },
  });
}

export function useClearChat() {
  const queryClient = useQueryClient();

  return useMutation<{ success: boolean; message: string; session_id: string }, Error, void>({
    mutationFn: () => apiService.clearChatSession(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chatHistory'] });
    },
  });
}
