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
  ResearchRun,
  ResearchRunListResponse,
  SearchResponse,
  DocumentChunkListResponse,
  HumanReviewRequest,
  DocumentConflict,
  DocumentFact,
  ComplianceRuleSet,
  ComplianceRule,
  ComplianceRun,
  ComplianceFinding,
  FATProject,
  FATRequirement,
  FATTestStep,
  FATDeviation,
  FATSignoff,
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
      // Do NOT manually set Content-Type here.
      // When axios detects FormData, it auto-sets:
      //   Content-Type: multipart/form-data; boundary=----XYZ...
      // Manually setting it without the boundary breaks multipart parsing on the server.
      headers: {
        'Content-Type': undefined,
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

  async searchDocuments(query: string): Promise<SearchResponse> {
    const response = await apiClient.get<SearchResponse>('/api/search', {
      params: { q: query },
    });
    return response.data;
  },

  async processDocument(docId: string): Promise<any> {
    const response = await apiClient.post(`/api/documents/${docId}/process`);
    return response.data;
  },

  async getDocumentChunks(docId: string, page = 1, pageSize = 20): Promise<DocumentChunkListResponse> {
    const response = await apiClient.get<DocumentChunkListResponse>(`/api/documents/${docId}/chunks`, {
      params: { page, page_size: pageSize }
    });
    return response.data;
  },

  async createCustomChunk(
    docId: string,
    content: string,
    section: string = 'Custom Evidence',
    pageNumber: number = 1
  ): Promise<{ id: string; chunk_index: number; content: string; page_number: number; section: string }> {
    const response = await apiClient.post(`/api/documents/${docId}/chunks`, {
      content,
      section,
      page_number: pageNumber,
    });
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

  // Phase 4 AI Research Analyst Agent Endpoints
  async startResearchRun(question: string): Promise<ResearchRun> {
    const response = await apiClient.post<ResearchRun>('/api/research/runs', { question });
    return response.data;
  },

  async getResearchRun(runId: string): Promise<ResearchRun> {
    const response = await apiClient.get<ResearchRun>(`/api/research/runs/${runId}`);
    return response.data;
  },

  async listResearchRuns(page: number = 1, pageSize: number = 20): Promise<ResearchRunListResponse> {
    const response = await apiClient.get<ResearchRunListResponse>('/api/research/runs', {
      params: { page, page_size: pageSize },
    });
    return response.data;
  },

  async cancelResearchRun(runId: string): Promise<ResearchRun> {
    const response = await apiClient.post<ResearchRun>(`/api/research/runs/${runId}/cancel`);
    return response.data;
  },

  async submitResearchReview(runId: string, reviewData: HumanReviewRequest): Promise<ResearchRun> {
    const response = await apiClient.post<ResearchRun>(`/api/research/runs/${runId}/review`, reviewData);
    return response.data;
  },

  async resumeResearchRun(runId: string): Promise<ResearchRun> {
    const response = await apiClient.post<ResearchRun>(`/api/research/runs/${runId}/resume`);
    return response.data;
  },

  async getMCPStatus(): Promise<{ status: string; server_name: string; version: string; tools_count: number }> {
    const response = await apiClient.get<{ status: string; server_name: string; version: string; tools_count: number }>(
      '/api/mcp/status'
    );
    return response.data;
  },

  // Phase 8 Conflict Center Endpoints
  async listConflicts(status?: string, severity?: string): Promise<DocumentConflict[]> {
    const response = await apiClient.get<DocumentConflict[]>('/api/conflicts', {
      params: { status, severity },
    });
    return response.data;
  },

  async getConflict(conflictId: string): Promise<DocumentConflict> {
    const response = await apiClient.get<DocumentConflict>(`/api/conflicts/${conflictId}`);
    return response.data;
  },

  async resolveConflict(conflictId: string, acceptedFactId: string, notes?: string): Promise<DocumentConflict> {
    const response = await apiClient.post<DocumentConflict>(`/api/conflicts/${conflictId}/resolve`, {
      accepted_fact_id: acceptedFactId,
      notes,
    });
    return response.data;
  },

  async unresolveConflict(conflictId: string, notes?: string): Promise<DocumentConflict> {
    const response = await apiClient.post<DocumentConflict>(`/api/conflicts/${conflictId}/unresolve`, {
      notes,
    });
    return response.data;
  },

  // Phase 9 Compliance Engine Endpoints
  async listRuleSets(): Promise<ComplianceRuleSet[]> {
    const response = await apiClient.get<ComplianceRuleSet[]>('/api/compliance/rule-sets');
    return response.data;
  },

  async getRuleSet(ruleSetId: string): Promise<ComplianceRuleSet> {
    const response = await apiClient.get<ComplianceRuleSet>(`/api/compliance/rule-sets/${ruleSetId}`);
    return response.data;
  },

  async createRuleSet(name: string, description?: string): Promise<ComplianceRuleSet> {
    const response = await apiClient.post<ComplianceRuleSet>('/api/compliance/rule-sets', { name, description });
    return response.data;
  },

  async addRule(
    ruleSetId: string,
    ruleData: { name: string; rule_text: string; category?: string; severity?: string; rule_type?: string; description?: string }
  ): Promise<ComplianceRule> {
    const response = await apiClient.post<ComplianceRule>(`/api/compliance/rule-sets/${ruleSetId}/rules`, ruleData);
    return response.data;
  },

  async updateRule(
    ruleId: string,
    updateData: { name?: string; rule_text?: string; category?: string; severity?: string; enabled?: boolean }
  ): Promise<ComplianceRule> {
    const response = await apiClient.patch<ComplianceRule>(`/api/compliance/rules/${ruleId}`, updateData);
    return response.data;
  },

  async deleteRule(ruleId: string): Promise<void> {
    await apiClient.delete(`/api/compliance/rules/${ruleId}`);
  },

  async startComplianceRun(ruleSetId: string, researchRunId?: string): Promise<ComplianceRun> {
    const response = await apiClient.post<ComplianceRun>('/api/compliance/runs', {
      rule_set_id: ruleSetId,
      research_run_id: researchRunId,
    });
    return response.data;
  },

  async getComplianceRun(runId: string): Promise<ComplianceRun> {
    const response = await apiClient.get<ComplianceRun>(`/api/compliance/runs/${runId}`);
    return response.data;
  },

  async getComplianceFindings(runId: string): Promise<ComplianceFinding[]> {
    const response = await apiClient.get<ComplianceFinding[]>(`/api/compliance/runs/${runId}/findings`);
    return response.data;
  },

  async approveFinding(findingId: string, notes?: string): Promise<ComplianceFinding> {
    const response = await apiClient.post<ComplianceFinding>(`/api/compliance/findings/${findingId}/approve`, { notes });
    return response.data;
  },

  async rejectFinding(findingId: string, notes?: string): Promise<ComplianceFinding> {
    const response = await apiClient.post<ComplianceFinding>(`/api/compliance/findings/${findingId}/reject`, { notes });
    return response.data;
  },

  async commitComplianceRun(runId: string): Promise<ComplianceRun> {
    const response = await apiClient.post<ComplianceRun>(`/api/compliance/runs/${runId}/commit`);
    return response.data;
  },

  // FINAL PHASE FAT Protocol Builder Endpoints
  async createFATProject(
    name: string,
    description?: string,
    equipmentDocId?: string,
    reqDocId?: string,
    researchRunId?: string,
    researchRunIds?: string[]
  ): Promise<FATProject> {
    const response = await apiClient.post<FATProject>('/api/fat/projects', {
      name,
      description,
      equipment_document_id: equipmentDocId,
      requirements_document_id: reqDocId,
      research_run_id: researchRunId,
      research_run_ids: researchRunIds || [],
    });
    return response.data;
  },

  async listFATProjects(): Promise<FATProject[]> {
    const response = await apiClient.get<FATProject[]>('/api/fat/projects');
    return response.data;
  },

  async getFATProject(projectId: string): Promise<FATProject> {
    const response = await apiClient.get<FATProject>(`/api/fat/projects/${projectId}`);
    return response.data;
  },

  async generateFATProtocol(projectId: string, researchRunId?: string, researchRunIds?: string[]): Promise<FATProject> {
    const response = await apiClient.post<FATProject>(
      `/api/fat/projects/${projectId}/generate`,
      null,
      {
        params: {
          research_run_id: researchRunId,
          research_run_ids: researchRunIds,
        },
      }
    );
    return response.data;
  },

  async approveFATProtocol(projectId: string): Promise<FATProject> {
    const response = await apiClient.post<FATProject>(`/api/fat/projects/${projectId}/approve`);
    return response.data;
  },

  async getFATRequirements(projectId: string): Promise<FATRequirement[]> {
    const response = await apiClient.get<FATRequirement[]>(`/api/fat/projects/${projectId}/requirements`);
    return response.data;
  },

  async getFATTestSteps(projectId: string): Promise<FATTestStep[]> {
    const response = await apiClient.get<FATTestStep[]>(`/api/fat/projects/${projectId}/test-steps`);
    return response.data;
  },

  async recordTestResult(stepId: string, actualResult: string, resultStatus: string, notes?: string): Promise<FATTestStep> {
    const response = await apiClient.post<FATTestStep>(`/api/fat/steps/${stepId}/result`, {
      actual_result: actualResult,
      result_status: resultStatus,
      notes,
    });
    return response.data;
  },

  async uploadTestAttachment(stepId: string, file: File): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post(`/api/fat/steps/${stepId}/attachments`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  async getFATDeviations(projectId: string): Promise<FATDeviation[]> {
    const response = await apiClient.get<FATDeviation[]>(`/api/fat/projects/${projectId}/deviations`);
    return response.data;
  },

  async resolveDeviation(deviationId: string, resolution: string, status: string = 'resolved'): Promise<FATDeviation> {
    const response = await apiClient.post<FATDeviation>(`/api/fat/deviations/${deviationId}/resolve`, {
      resolution,
      status,
    });
    return response.data;
  },

  async addFATSignoff(projectId: string, role: string, representativeName: string): Promise<FATSignoff> {
    const response = await apiClient.post<FATSignoff>(`/api/fat/projects/${projectId}/signoff`, {
      role,
      representative_name: representativeName,
    });
    return response.data;
  },

  getFATExportUrl(projectId: string): string {
    const baseUrl = API_BASE_URL || window.location.origin;
    return `${baseUrl}/api/fat/projects/${projectId}/export`;
  },

  async exportFATPDF(projectId: string): Promise<Blob> {
    const response = await apiClient.get(`/api/fat/projects/${projectId}/export`, {
      responseType: 'blob',
    });
    return new Blob([response.data], { type: 'application/pdf' });
  },

  async downloadFATPDF(projectId: string, projectName: string = 'FAT_Protocol'): Promise<void> {
    const response = await apiClient.get(`/api/fat/projects/${projectId}/export`, {
      responseType: 'blob',
    });
    const blob = new Blob([response.data], { type: 'application/pdf' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${projectName.replace(/\s+/g, '_')}_Record_Copy.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};

export const api = apiService;
