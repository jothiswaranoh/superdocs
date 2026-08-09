export interface HealthStatus {
  status: string;
  version: string;
  timestamp: string;
  services: {
    superdocs: string;
    mcp: string;
    storage: string;
  };
}

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  role: 'user' | 'admin';
  status: 'active' | 'disabled';
  created_at: string;
  avatar_url?: string | null;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface SignupRequest {
  full_name: string;
  email: string;
  password: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export interface UserListResponse {
  success: boolean;
  total_count: number;
  data: UserProfile[];
}

export interface ActionItem {
  task: string;
  owner?: string | null;
  due_date?: string | null;
}

export interface DocumentItem {
  id: string;
  title: string;
  file_type: string;
  size_bytes: number;
  uploaded_at: string;
  tags: string[];
  status: 'indexed' | 'processing' | 'error';
  summary?: string;
  author?: string;
  category?: string;
  confidence?: number;
  superdocs_id?: string;
  reason?: string;
  sync_status?: 'synced' | 'failed' | 'pending';
  action_items?: ActionItem[];
  decisions?: string[];
  user_id?: string;
  uploaded_by?: string;
}

export interface DocumentListResponse {
  success: boolean;
  total_count: number;
  data: DocumentItem[];
}

export interface UploadJobData {
  job_id: string;
  filename: string;
  file_size_bytes: number;
  content_type: string;
  status: string;
  uploaded_at: string;
}

export interface UploadResponse {
  success: boolean;
  message: string;
  data: UploadJobData;
}

export interface JobStatusData {
  job_id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress_percentage: number;
  message: string;
  created_at: string;
  updated_at: string;
  result?: Record<string, any> | null;
}

export interface JobStatusResponse {
  success: boolean;
  message: string;
  data: JobStatusData;
}

export interface AnalyzeDocumentItem {
  doc_id: string;
  superdocs_id?: string;
  filename: string;
  category: string;
  confidence: number;
  reason?: string;
  sync_status: 'synced' | 'failed';
  summary_snippet?: string;
}

export interface AnalyzeResponse {
  success: boolean;
  message: string;
  total_analyzed: number;
  total_synced?: number;
  total_failed?: number;
  data: AnalyzeDocumentItem[];
}

export interface SummarizeDocumentItem {
  doc_id: string;
  superdocs_id?: string;
  filename: string;
  summary: string;
  category?: string;
  confidence?: number;
}

export interface SummarizeResponse {
  success: boolean;
  message: string;
  total_summarized: number;
  total_failed?: number;
  data: SummarizeDocumentItem[];
}

export interface ExtractActionItemsDocumentResult {
  doc_id: string;
  superdocs_id?: string;
  filename: string;
  action_items: ActionItem[];
  decisions: string[];
}

export interface ExtractActionItemsResponse {
  success: boolean;
  message: string;
  total_processed: number;
  total_failed?: number;
  data: ExtractActionItemsDocumentResult[];
}

export interface SuperdocsSummarizeResponse {
  success: boolean;
  session_id: string;
  executive_summary: string;
  key_findings: string[];
  important_decisions: string[];
  raw_response: string;
}

export interface SuperdocsActionItem {
  task: string;
  owner?: string | null;
  due_date?: string | null;
  priority?: string | null;
}

export interface SuperdocsActionItemsResponse {
  success: boolean;
  session_id: string;
  action_items: SuperdocsActionItem[];
  raw_response: string;
}

export interface ProjectReport {
  title: string;
  markdown_content: string;
  executive_summary: string;
  current_project_status: string;
  key_themes: string[];
  major_decisions: string[];
  cross_document_action_items: SuperdocsActionItem[];
  risks: string[];
  recommendations: string[];
  next_milestones: string[];
  superdocs_report_id?: string | null;
  generated_at: string;
}

export interface ProjectReportResponse {
  success: boolean;
  message: string;
  data: ProjectReport;
}

export interface ReportItem {
  id: string;
  title: string;
  report_type: string;
  markdown_content: string;
  generated_by: string;
  user_id: string;
  generated_at: string;
  document_count: number;
  status: string;
}

export interface ReportListResponse {
  success: boolean;
  total_count: number;
  data: ReportItem[];
}

export interface MCPToolCall {
  tool_name: string;
  arguments: Record<string, any>;
  result: string;
  status: string;
}

export interface AgentStepLog {
  step_number: number;
  title: string;
  status: string;
  details?: string | null;
}

export interface AgentRunResponse {
  success: boolean;
  session_id: string;
  plan: string[];
  logs: AgentStepLog[];
  tool_calls: MCPToolCall[];
  final_answer: string;
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  sources?: { title: string; snippet: string; docId: string }[];
}

export interface ResearchReport {
  id: string;
  title: string;
  date: string;
  sourcesCount: number;
  status: 'ready' | 'generating';
  summary: string;
  category: string;
}
