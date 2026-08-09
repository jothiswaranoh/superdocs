import { useQuery } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { HealthStatus } from '../types';

export function useHealth() {
  return useQuery<HealthStatus>({
    queryKey: ['health'],
    queryFn: () => apiService.getHealth(),
    refetchInterval: 30000, // check every 30s
    retry: 2,
  });
}
