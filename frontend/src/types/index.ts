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
  status: 'indexed' | 'processing' | 'error' | 'ready' | 'uploaded' | string;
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
  page_count?: number;
  chunk_count?: number;
  processing_error?: string;
}

export interface DocumentListResponse {
  success: boolean;
  total_count: number;
  data: DocumentItem[];
}

export interface DocumentChunk {
  id: string;
  chunk_index: number;
  content: string;
  page_number?: number;
  section?: string;
}

export interface DocumentChunkListResponse {
  items: DocumentChunk[];
  page: number;
  page_size: number;
  total: number;
}

export interface SearchResultItem {
  document_id: string;
  document_name: string;
  chunk_id: string;
  content: string;
  page_number?: number;
  section?: string;
}

export interface SearchResponse {
  items: SearchResultItem[];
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

export interface Claim {
  text: string;
  source_chunk_ids: string[];
}

export interface SourceReference {
  chunk_id: string;
  document_id: string;
  document_name: string;
  page_number?: number | null;
  section?: string | null;
  snippet?: string | null;
  content?: string | null;
  similarity?: number | null;
}

export interface GroundedAnswer {
  answer: string;
  claims: Claim[];
  sources: SourceReference[];
  is_sufficient_evidence: boolean;
}

export interface ClaimReview {
  claim_index: number;
  status: 'approved' | 'rejected';
  comment?: string | null;
}

export interface HumanReviewRequest {
  decision: 'approved' | 'rejected' | 'partially_approved';
  claim_reviews: ClaimReview[];
  reviewer_notes?: string | null;
}

export interface ResearchRunStep {
  id: string;
  run_id: string;
  step_name: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped';
  input_summary?: string | null;
  output_summary?: string | null;
  error?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  metadata?: Record<string, any> | null;
}

export interface ResearchRun {
  id: string;
  question: string;
  status: 'pending' | 'running' | 'recovering' | 'awaiting_review' | 'completed' | 'failed' | 'cancelled' | 'rejected' | 'approved' | 'partially_approved';
  current_step: string;
  result?: GroundedAnswer | null;
  proposed_result?: GroundedAnswer | null;
  review_status?: string | null;
  review_decisions?: any | null;
  reviewed_at?: string | null;
  reviewer_notes?: string | null;
  completed_steps?: string[];
  last_checkpoint_at?: string | null;
  recovery_count?: number;
  error?: string | null;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  created_at: string;
  updated_at: string;
  steps: ResearchRunStep[];
}

export interface DocumentFact {
  id: string;
  document_id: string;
  chunk_id: string;
  document_name: string;
  subject: string;
  attribute: string;
  value: string;
  normalized_value?: number | null;
  unit?: string | null;
  fact_type: string;
  confidence: number;
  source_text?: string | null;
  page_number?: number | null;
  section?: string | null;
}

export interface DocumentConflict {
  id: string;
  subject: string;
  attribute: string;
  status: 'open' | 'under_review' | 'resolved' | 'unresolved';
  severity: 'low' | 'medium' | 'high';
  description?: string | null;
  accepted_fact_id?: string | null;
  reviewer?: string | null;
  reviewer_notes?: string | null;
  resolved_at?: string | null;
  created_at: string;
  updated_at: string;
  conflicting_facts: DocumentFact[];
}

export interface ComplianceRule {
  id: string;
  rule_set_id: string;
  name: string;
  description?: string | null;
  rule_text: string;
  category: string;
  severity: string;
  rule_type: string;
  version: number;
  enabled: boolean;
}

export interface ComplianceRuleSet {
  id: string;
  name: string;
  description?: string | null;
  version: number;
  enabled: boolean;
  rules: ComplianceRule[];
}

export interface ComplianceFindingSource {
  id: string;
  document_id: string;
  chunk_id: string;
  document_name: string;
  page_number?: number | null;
  section?: string | null;
  source_text: string;
  relevance: number;
}

export interface ComplianceFinding {
  id: string;
  compliance_run_id: string;
  rule_id: string;
  rule_version: number;
  rule_name: string;
  status: 'pass' | 'fail' | 'insufficient_evidence' | 'conflict' | 'not_applicable';
  severity: 'low' | 'medium' | 'high';
  summary: string;
  details?: string | null;
  confidence: number;
  review_status: 'pending' | 'approved' | 'rejected';
  reviewer?: string | null;
  reviewer_notes?: string | null;
  reviewed_at?: string | null;
  sources: ComplianceFindingSource[];
}

export interface ComplianceRun {
  id: string;
  rule_set_id: string;
  rule_set_version: number;
  status: 'pending' | 'running' | 'awaiting_review' | 'completed' | 'failed' | 'cancelled';
  current_rule?: string | null;
  completed_rules?: string[] | null;
  findings_count: number;
  recovery_count: number;
  error?: string | null;
  created_at: string;
  completed_at?: string | null;
}

export interface FATProject {
  id: string;
  name: string;
  description?: string | null;
  status: 'draft' | 'generating' | 'awaiting_review' | 'approved' | 'in_execution' | 'completed' | 'exported' | 'failed';
  equipment_document_id?: string | null;
  requirements_document_id?: string | null;
  research_run_id?: string | null;
  research_run_ids?: string[] | null;
  created_by?: string | null;
  created_at: string;
  updated_at: string;
  requirements_count: number;
  test_steps_count: number;
  deviations_count: number;
}

export interface FATRequirement {
  id: string;
  fat_project_id: string;
  requirement_code: string;
  title: string;
  description: string;
  category: string;
  priority: string;
  status: string;
  source_document_id?: string | null;
  page_number?: number | null;
  section?: string | null;
  source_text?: string | null;
}

export interface FATTestStepAttachment {
  id: string;
  test_step_id: string;
  file_name: string;
  content_type: string;
  file_size: number;
}

export interface FATTestStep {
  id: string;
  fat_project_id: string;
  step_number: number;
  title: string;
  description?: string | null;
  procedure: string;
  acceptance_criteria: string;
  expected_result: string;
  actual_result?: string | null;
  result_status: 'pending' | 'pass' | 'fail' | 'not_tested' | 'not_applicable';
  notes?: string | null;
  status: string;
  attachments: FATTestStepAttachment[];
}

export interface FATDeviation {
  id: string;
  fat_project_id: string;
  test_step_id?: string | null;
  deviation_number: string;
  description: string;
  severity: string;
  status: string;
  owner?: string | null;
  resolution?: string | null;
}

export interface FATSignoff {
  id: string;
  fat_project_id: string;
  role: 'supplier' | 'customer';
  representative_name: string;
  signed_at: string;
}

export interface ResearchRunListResponse {
  items: ResearchRun[];
  total: number;
  page: number;
  page_size: number;
}
