import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { AgentRunResponse } from '../types';

export function useAgent() {
  const queryClient = useQueryClient();

  return useMutation<AgentRunResponse, Error, string>({
    mutationFn: (prompt: string) => apiService.runAIAgent(prompt),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agentHistory'] });
    },
  });
}
