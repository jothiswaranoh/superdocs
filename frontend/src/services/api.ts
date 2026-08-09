import axios from 'axios';
import {
  HealthStatus,
  DocumentListResponse,
  UploadResponse,
  JobStatusResponse,
  AnalyzeResponse,
  SummarizeResponse,
  ExtractActionItemsResponse,
  SuperdocsSummarizeResponse,
  SuperdocsActionItemsResponse,
  ProjectReportResponse,
  ProjectReport,
  ActionItem,
  AgentRunResponse,
  UserProfile,
  LoginRequest,
  SignupRequest,
  AuthTokenResponse,
  UserListResponse,
  ReportItem,
  ReportListResponse,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Interceptor to attach Authorization Bearer token to all requests
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('superdocs_auth_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

export const apiService = {
  // Check health endpoint GET /health
  async getHealth(): Promise<HealthStatus> {
    const response = await apiClient.get<HealthStatus>('/health');
    return response.data;
  },

  // Authentication API Endpoints (SuperDocs Source of Truth)
  async login(payload: LoginRequest): Promise<AuthTokenResponse> {
    const response = await apiClient.post<AuthTokenResponse>('/api/auth/login', payload);
    return response.data;
  },

  async signup(payload: SignupRequest): Promise<AuthTokenResponse> {
    const response = await apiClient.post<AuthTokenResponse>('/api/auth/signup', payload);
    return response.data;
  },

  async logout(): Promise<{ success: boolean; message: string }> {
    const response = await apiClient.post<{ success: boolean; message: string }>('/api/auth/logout');
    return response.data;
  },

  async getMe(): Promise<UserProfile> {
    const response = await apiClient.get<UserProfile>('/api/auth/me');
    return response.data;
  },

  // Admin User Management Endpoints (Requires Admin Role)
  async getUsers(): Promise<UserListResponse> {
    const response = await apiClient.get<UserListResponse>('/api/users');
    return response.data;
  },

  async updateUserStatus(userId: string, status: 'active' | 'disabled'): Promise<UserProfile> {
    const response = await apiClient.patch<UserProfile>(`/api/users/${userId}/status`, { status });
    return response.data;
  },

  async updateUserRole(userId: string, role: 'user' | 'admin'): Promise<UserProfile> {
    const response = await apiClient.patch<UserProfile>(`/api/users/${userId}/role`, { role });
    return response.data;
  },

  async deleteUser(userId: string): Promise<{ success: boolean; message: string }> {
    const response = await apiClient.delete<{ success: boolean; message: string }>(`/api/users/${userId}`);
    return response.data;
  },

  // GET /api/documents
  async getDocuments(): Promise<DocumentListResponse> {
    const response = await apiClient.get<DocumentListResponse>('/api/documents');
    return response.data;
  },

  // POST /api/upload with real-time upload progress tracking
  async uploadDocument(
    file: File,
    onProgress?: (percentage: number) => void
  ): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post<UploadResponse>('/api/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        if (progressEvent.total && onProgress) {
          const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(percentCompleted);
        }
      },
    });
    return response.data;
  },

  // POST /api/analyze - AI document categorization
  async analyzeDocuments(): Promise<AnalyzeResponse> {
    const response = await apiClient.post<AnalyzeResponse>('/api/analyze');
    return response.data;
  },

  // AI Agent (MCP Showcase) Endpoint: POST /api/agent/run
  async runAIAgent(prompt: string): Promise<AgentRunResponse> {
    const response = await apiClient.post<AgentRunResponse>('/api/agent/run', { prompt });
    return response.data;
  },

  // Single-Document AI Analysis Endpoints
  async summarizeSingleDocument(docId: string): Promise<{ success: boolean; doc_id: string; summary: string }> {
    const response = await apiClient.post<{ success: boolean; doc_id: string; summary: string }>(
      `/api/documents/${docId}/summarize`
    );
    return response.data;
  },

  async extractSingleDocumentActionItems(docId: string): Promise<{
    success: boolean;
    doc_id: string;
    action_items: ActionItem[];
    decisions: string[];
  }> {
    const response = await apiClient.post<{
      success: boolean;
      doc_id: string;
      action_items: ActionItem[];
      decisions: string[];
    }>(`/api/documents/${docId}/action-items`);
    return response.data;
  },

  // Project-Level Report Endpoints
  async getProjectReport(): Promise<ProjectReportResponse> {
    const response = await apiClient.get<ProjectReportResponse>('/api/project-report');
    return response.data;
  },

  async generateProjectReport(): Promise<ProjectReportResponse> {
    const response = await apiClient.post<ProjectReportResponse>('/api/project-report');
    return response.data;
  },

  async saveReportToSuperdocs(report: ProjectReport): Promise<{ success: boolean; message: string }> {
    const response = await apiClient.post<{ success: boolean; message: string }>(
      '/api/project-report/save-superdocs',
      report
    );
    return response.data;
  },

  // Reports Library Endpoints
  async getReports(type?: string, userId?: string): Promise<ReportListResponse> {
    const params: Record<string, string> = {};
    if (type && type !== 'all') params.type = type;
    if (userId && userId !== 'all') params.user_id = userId;
    const response = await apiClient.get<ReportListResponse>('/api/reports', { params });
    return response.data;
  },

  async saveReportItem(data: { title: string; report_type?: string; markdown_content: string; document_count?: number }): Promise<ReportItem> {
    const response = await apiClient.post<ReportItem>('/api/reports', data);
    return response.data;
  },

  async getReportById(reportId: string): Promise<ReportItem> {
    const response = await apiClient.get<ReportItem>(`/api/reports/${reportId}`);
    return response.data;
  },

  async deleteReportItem(reportId: string): Promise<{ success: boolean; message: string }> {
    const response = await apiClient.delete<{ success: boolean; message: string }>(`/api/reports/${reportId}`);
    return response.data;
  },

  // AI Project Chat Endpoints
  async sendChatMessage(message: string): Promise<{
    success: boolean;
    session_id: string;
    message: { id: string; role: 'user' | 'assistant'; content: string; timestamp: string };
  }> {
    const response = await apiClient.post<{
      success: boolean;
      session_id: string;
      message: { id: string; role: 'user' | 'assistant'; content: string; timestamp: string };
    }>('/api/chat', { message });
    return response.data;
  },

  async clearChatSession(): Promise<{ success: boolean; message: string; session_id: string }> {
    const response = await apiClient.post<{ success: boolean; message: string; session_id: string }>(
      '/api/chat/clear'
    );
    return response.data;
  },

  // Batch Summarize / Action Items
  async summarizeDocuments(docIds?: string[]): Promise<SummarizeResponse> {
    const payload = docIds && docIds.length > 0 ? { doc_ids: docIds } : undefined;
    const response = await apiClient.post<SummarizeResponse>('/api/summarize', payload);
    return response.data;
  },

  async extractActionItems(docIds?: string[]): Promise<ExtractActionItemsResponse> {
    const payload = docIds && docIds.length > 0 ? { doc_ids: docIds } : undefined;
    const response = await apiClient.post<ExtractActionItemsResponse>('/api/action-items', payload);
    return response.data;
  },

  async superdocsSummarize(docIds?: string[]): Promise<SuperdocsSummarizeResponse> {
    const payload = docIds && docIds.length > 0 ? { doc_ids: docIds } : undefined;
    const response = await apiClient.post<SuperdocsSummarizeResponse>('/api/superdocs/summarize', payload);
    return response.data;
  },

  async superdocsExtractActionItems(docIds?: string[]): Promise<SuperdocsActionItemsResponse> {
    const payload = docIds && docIds.length > 0 ? { doc_ids: docIds } : undefined;
    const response = await apiClient.post<SuperdocsActionItemsResponse>('/api/superdocs/action-items', payload);
    return response.data;
  },

  // GET /api/jobs/{job_id}
  async getJobStatus(jobId: string): Promise<JobStatusResponse> {
    const response = await apiClient.get<JobStatusResponse>(`/api/jobs/${jobId}`);
    return response.data;
  },

  // DELETE /api/documents/{doc_id}
  async deleteDocument(docId: string): Promise<{ success: boolean; message: string }> {
    const response = await apiClient.delete<{ success: boolean; message: string }>(`/api/documents/${docId}`);
    return response.data;
  },

  // Helper to get download URL for physical file
  getDownloadUrl(docId: string): string {
    const baseUrl = API_BASE_URL || window.location.origin;
    return `${baseUrl}/api/documents/${docId}/download`;
  },
};
