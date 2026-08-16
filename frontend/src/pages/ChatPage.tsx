import * as React from 'react';
import { useState, useEffect, useRef } from 'react';
import {
  Sparkles,
  Search,
  CheckCircle2,
  XCircle,
  Clock,
  Loader2,
  FileText,
  AlertTriangle,
  History,
  Send,
  Ban,
  Bot,
  HelpCircle,
  Database,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  ShieldCheck,
  ThumbsUp,
  ThumbsDown,
  Check,
  X,
  MessageSquare,
  RotateCcw,
  AlertCircle,
  GitCompare,
  CheckSquare,
  Plus,
  Edit2,
  Trash2,
  Play,
  Layers,
  FileSpreadsheet,
  Download,
  Camera,
  ClipboardList,
  UserCheck,
  Eye,
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Card, CardContent } from '../components/ui/card';
import { useToast } from '../components/ui/toast';
import { api } from '../services/api';
import { PdfViewerModal } from '../components/ui/PdfViewerModal';
import {
  ResearchRun,
  ResearchRunStep,
  GroundedAnswer,
  SourceReference,
  ClaimReview,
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
} from '../types';

export function ChatPage() {
  const { toast } = useToast();
  const [question, setQuestion] = useState('');
  const [currentRun, setCurrentRun] = useState<ResearchRun | null>(null);
  const [historyRuns, setHistoryRuns] = useState<ResearchRun[]>([]);
  const [conflicts, setConflicts] = useState<DocumentConflict[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isHistoryOpen, setIsHistoryOpen] = useState(false);
  const [isConflictCenterOpen, setIsConflictCenterOpen] = useState(false);
  const [isComplianceOpen, setIsComplianceOpen] = useState(false);
  const [isFATOpen, setIsFATOpen] = useState(false);

  // PDF Viewer Modal State
  const [pdfViewerState, setPdfViewerState] = useState<{
    isOpen: boolean;
    documentName?: string;
    docId?: string;
    pdfBlobUrl?: string;
    initialPage?: number;
  }>({ isOpen: false });

  const handleOpenPdf = (documentName?: string, pageNumber?: number, docId?: string, pdfBlobUrl?: string) => {
    setPdfViewerState({
      isOpen: true,
      documentName: documentName || 'Document.pdf',
      docId,
      pdfBlobUrl,
      initialPage: pageNumber || 1,
    });
  };

  // Conflict Filter State
  const [conflictFilterTab, setConflictFilterTab] = useState<'all' | 'open' | 'resolved'>('all');

  // Phase 9 Compliance State
  const [ruleSets, setRuleSets] = useState<ComplianceRuleSet[]>([]);
  const [selectedRuleSet, setSelectedRuleSet] = useState<ComplianceRuleSet | null>(null);
  const [activeComplianceRun, setActiveComplianceRun] = useState<ComplianceRun | null>(null);
  const [complianceFindings, setComplianceFindings] = useState<ComplianceFinding[]>([]);
  const [isEvaluatingCompliance, setIsEvaluatingCompliance] = useState(false);

  // FINAL PHASE FAT Protocol Builder State
  const [fatProjects, setFatProjects] = useState<FATProject[]>([]);
  const [activeFATProject, setActiveFATProject] = useState<FATProject | null>(null);
  const [fatRequirements, setFatRequirements] = useState<FATRequirement[]>([]);
  const [fatTestSteps, setFatTestSteps] = useState<FATTestStep[]>([]);
  const [fatDeviations, setFatDeviations] = useState<FATDeviation[]>([]);
  const [isGeneratingFAT, setIsGeneratingFAT] = useState(false);

  // FAT New Project Form State
  const [showNewFATModal, setShowNewFATModal] = useState(false);
  const [newFATName, setNewFATName] = useState('');
  const [newFATDesc, setNewFATDesc] = useState('');
  const [selectedResearchRunId, setSelectedResearchRunId] = useState<string>('');
  const [selectedResearchRunIds, setSelectedResearchRunIds] = useState<string[]>([]);
  const [availableResearchRuns, setAvailableResearchRuns] = useState<ResearchRun[]>([]);

  const toggleResearchRunSelection = (runId: string) => {
    setSelectedResearchRunIds((prev) =>
      prev.includes(runId) ? prev.filter((id) => id !== runId) : [...prev, runId]
    );
  };

  // FAT Test Execution Form State
  const [stepActualResults, setStepActualResults] = useState<Record<string, string>>({});
  const [stepNotes, setStepNotes] = useState<Record<string, string>>({});

  // FAT Signoff Form State
  const [supplierRep, setSupplierRep] = useState('');
  const [customerRep, setCustomerRep] = useState('');

  // MCP Info State
  const [mcpInfo, setMcpInfo] = useState<{ status: string; tools_count: number } | null>(null);

  // Left Evidence & Document Viewer State
  const [isLeftViewerOpen, setIsLeftViewerOpen] = useState(true);
  const [viewerTab, setViewerTab] = useState<'retrieved' | 'documents'>('retrieved');
  const [highlightedChunkId, setHighlightedChunkId] = useState<string | null>(null);
  const [documentsList, setDocumentsList] = useState<any[]>([]);
  const [selectedDocIdForChunks, setSelectedDocIdForChunks] = useState<string | null>(null);
  const [docChunks, setDocChunks] = useState<any[]>([]);

  // Add Chunk Modal State
  const [showAddChunkModal, setShowAddChunkModal] = useState(false);
  const [addChunkTargetDocId, setAddChunkTargetDocId] = useState<string>('');
  const [addChunkContent, setAddChunkContent] = useState('');
  const [addChunkSection, setAddChunkSection] = useState('Custom Evidence');
  const [addChunkPage, setAddChunkPage] = useState(1);
  const [isSubmittingChunk, setIsSubmittingChunk] = useState(false);

  // Add Rule Modal State
  const [showAddRuleModal, setShowAddRuleModal] = useState(false);
  const [newRuleName, setNewRuleName] = useState('');
  const [newRuleText, setNewRuleText] = useState('');
  const [newRuleCategory, setNewRuleCategory] = useState('Safety & Compliance');
  const [newRuleSeverity, setNewRuleSeverity] = useState('high');
  const [isSubmittingRule, setIsSubmittingRule] = useState(false);

  // New Rule Set Modal State
  const [showNewRuleSetModal, setShowNewRuleSetModal] = useState(false);
  const [newRuleSetName, setNewRuleSetName] = useState('');
  const [newRuleSetDesc, setNewRuleSetDesc] = useState('');
  const [isSubmittingRuleSet, setIsSubmittingRuleSet] = useState(false);

  const handleCreateRuleSetSubmit = async () => {
    if (!newRuleSetName.trim()) {
      toast('Name Required', 'Please enter a name for the new rule set.', 'warning');
      return;
    }
    setIsSubmittingRuleSet(true);
    try {
      const rs = await api.createRuleSet(newRuleSetName.trim(), newRuleSetDesc.trim());
      await fetchRuleSets();
      setSelectedRuleSet(rs);
      setShowNewRuleSetModal(false);
      setNewRuleSetName('');
      setNewRuleSetDesc('');
      toast('Rule Set Created', `Compliance Rule Set '${rs.name}' initialized.`, 'success');
    } catch (err: any) {
      toast('Failed to create rule set', err.message || String(err), 'error');
    } finally {
      setIsSubmittingRuleSet(false);
    }
  };

  const handleAddRuleSubmit = async () => {
    if (!selectedRuleSet) return;
    if (!newRuleName.trim() || !newRuleText.trim()) {
      toast('Required Fields Missing', 'Please enter both Rule Name and Requirement Text.', 'warning');
      return;
    }
    setIsSubmittingRule(true);
    try {
      await api.addRule(selectedRuleSet.id, {
        name: newRuleName.trim(),
        rule_text: newRuleText.trim(),
        category: newRuleCategory.trim(),
        severity: newRuleSeverity,
        description: newRuleText.trim(),
      });
      await fetchRuleSets();
      const updatedRs = await api.getRuleSet(selectedRuleSet.id);
      setSelectedRuleSet(updatedRs);
      setShowAddRuleModal(false);
      setNewRuleName('');
      setNewRuleText('');
      toast('Compliance Rule Added', `Rule '${newRuleName}' added to rule set '${selectedRuleSet.name}'.`, 'success');
    } catch (err: any) {
      toast('Failed to add rule', err.message || String(err), 'error');
    } finally {
      setIsSubmittingRule(false);
    }
  };

  // Polling interval refs
  const pollTimerRef = useRef<NodeJS.Timeout | null>(null);

  const fetchDocumentsForViewer = async () => {
    try {
      const res = await api.getDocuments();
      setDocumentsList(res.data);
      if (res.data.length > 0 && !addChunkTargetDocId) {
        setAddChunkTargetDocId(res.data[0].id);
      }
    } catch (err) {
      console.error('Failed to fetch documents for viewer:', err);
    }
  };

  const fetchChunksForDoc = async (docId: string) => {
    setSelectedDocIdForChunks(docId);
    try {
      const res = await api.getDocumentChunks(docId, 1, 100);
      setDocChunks(res.items);
    } catch (err) {
      console.error('Failed to fetch document chunks:', err);
    }
  };

  const handleAddCustomChunkSubmit = async () => {
    if (!addChunkTargetDocId) {
      toast('Target Document Required', 'Please select a document to attach the chunk.', 'warning');
      return;
    }
    if (!addChunkContent.trim()) {
      toast('Chunk Text Required', 'Please enter content text for the new chunk.', 'warning');
      return;
    }
    setIsSubmittingChunk(true);
    try {
      await api.createCustomChunk(
        addChunkTargetDocId,
        addChunkContent.trim(),
        addChunkSection.trim() || 'Custom Evidence',
        addChunkPage || 1
      );
      toast('Custom Chunk Added', 'Chunk indexed into vector database & pgvector embeddings generated.', 'success');
      setShowAddChunkModal(false);
      setAddChunkContent('');
      fetchDocumentsForViewer();
      if (selectedDocIdForChunks === addChunkTargetDocId) {
        fetchChunksForDoc(addChunkTargetDocId);
      }
    } catch (err: any) {
      toast('Failed to add chunk', err.message || String(err), 'error');
    } finally {
      setIsSubmittingChunk(false);
    }
  };

  const handleCitationClick = (chunkId: string) => {
    setIsLeftViewerOpen(true);
    setViewerTab('retrieved');
    setHighlightedChunkId(chunkId);
    toast('Citation Highlighted', `Jumped to evidence chunk #${chunkId}`, 'info');
  };

  const fetchHistory = async () => {
    try {
      const res = await api.listResearchRuns(1, 20);
      setHistoryRuns(res.items);
    } catch (err) {
      console.error('Failed to fetch research run history:', err);
    }
  };

  const fetchConflicts = async () => {
    try {
      const res = await api.listConflicts();
      setConflicts(res);
    } catch (err) {
      console.error('Failed to fetch document conflicts:', err);
    }
  };

  const fetchRuleSets = async () => {
    try {
      const sets = await api.listRuleSets();
      setRuleSets(sets);
      if (sets.length > 0 && !selectedRuleSet) {
        setSelectedRuleSet(sets[0]);
      }
    } catch (err) {
      console.error('Failed to fetch compliance rule sets:', err);
    }
  };

  const fetchFATProjects = async () => {
    try {
      const projects = await api.listFATProjects();
      setFatProjects(projects);
      if (projects.length > 0 && !activeFATProject) {
        loadFATProjectDetails(projects[0].id);
      }
      const runsRes = await api.listResearchRuns(1, 50);
      setAvailableResearchRuns(runsRes.items || []);
    } catch (err) {
      console.error('Failed to fetch FAT projects or research runs:', err);
    }
  };

  const loadFATProjectDetails = async (projectId: string) => {
    try {
      const p = await api.getFATProject(projectId);
      setActiveFATProject(p);
      setSelectedResearchRunId(p.research_run_id || '');
      const restoredIds = p.research_run_ids || (p.research_run_id ? [p.research_run_id] : []);
      setSelectedResearchRunIds(restoredIds);
      const reqs = await api.getFATRequirements(projectId);
      setFatRequirements(reqs);
      const steps = await api.getFATTestSteps(projectId);
      setFatTestSteps(steps);
      const devs = await api.getFATDeviations(projectId);
      setFatDeviations(devs);
    } catch (err) {
      console.error('Failed to load FAT project details:', err);
    }
  };

  useEffect(() => {
    fetchHistory();
    fetchConflicts();
    fetchRuleSets();
    fetchFATProjects();
    fetchDocumentsForViewer();
    api.getMCPStatus().then((data) => setMcpInfo(data)).catch((err) => console.error('MCP status error:', err));
  }, []);

  // Poll active research run while running/pending
  useEffect(() => {
    if (!currentRun || ['completed', 'failed', 'cancelled'].includes(currentRun.status)) {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
      return;
    }

    pollTimerRef.current = setInterval(async () => {
      try {
        const updated = await api.getResearchRun(currentRun.id);
        setCurrentRun(updated);
        if (['completed', 'awaiting_review', 'failed', 'cancelled'].includes(updated.status)) {
          fetchHistory();
        }
      } catch (err) {
        console.error('Error polling research run:', err);
      }
    }, 2000);

    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, [currentRun?.id, currentRun?.status]);

  const handleStartResearch = async (promptText?: string) => {
    const q = (promptText || question).trim();
    if (!q || isSubmitting) return;

    setIsSubmitting(true);
    setQuestion('');
    setIsFATOpen(false);
    setIsComplianceOpen(false);
    setIsConflictCenterOpen(false);
    try {
      const run = await api.startResearchRun(q);
      setCurrentRun(run);
    } catch (err: any) {
      toast('Failed to start research run', err.message || String(err), 'error');
    } finally {
      setIsSubmitting(false);
    }
  };

  const [claimDecisions, setClaimDecisions] = useState<Record<number, 'approved' | 'rejected'>>({});

  const handleClaimToggle = (idx: number, status: 'approved' | 'rejected') => {
    setClaimDecisions((prev) => ({ ...prev, [idx]: status }));
    toast('Claim Review Updated', `Claim #${idx + 1} marked as ${status.toUpperCase()}. Click 'Approve & Commit' to submit.`, status === 'approved' ? 'info' : 'warning');
  };

  const handleReviewSubmit = async (forcedDecision?: 'approved' | 'rejected') => {
    if (!currentRun) return;
    try {
      const claims = currentRun.proposed_result?.claims || currentRun.result?.claims || [];
      const reviews: ClaimReview[] = claims.map((_, idx) => {
        let status: 'approved' | 'rejected' = 'approved';
        if (forcedDecision === 'rejected') {
          status = 'rejected';
        } else if (forcedDecision === 'approved') {
          status = 'approved';
        } else {
          status = claimDecisions[idx] || 'approved';
        }
        return {
          claim_index: idx,
          status: status,
          comment: status === 'approved' ? 'Approved by reviewer' : 'Rejected by reviewer',
        };
      });

      const approvedCount = reviews.filter((r) => r.status === 'approved').length;
      const rejectedCount = reviews.filter((r) => r.status === 'rejected').length;

      let finalDecision: 'approved' | 'partially_approved' | 'rejected' = 'approved';
      if (rejectedCount === reviews.length && reviews.length > 0) {
        finalDecision = 'rejected';
      } else if (approvedCount > 0 && rejectedCount > 0) {
        finalDecision = 'partially_approved';
      } else if (forcedDecision) {
        finalDecision = forcedDecision;
      }

      const req: HumanReviewRequest = {
        decision: finalDecision,
        claim_reviews: reviews,
        reviewer_notes: `Human Review submitted via SuperDocs Studio.`,
      };

      const updated = await api.submitResearchReview(currentRun.id, req);
      setCurrentRun(updated);
      toast('Human Review Submitted', `Result committed as ${updated.status}.`, updated.status === 'rejected' ? 'warning' : 'success');
      fetchHistory();
    } catch (err: any) {
      toast('Failed to submit human review', err.message || String(err), 'error');
    }
  };

  const handleCreateFATProject = async () => {
    if (!newFATName.trim()) {
      toast('Project Name Required', 'Please enter a name for the new FAT project.', 'warning');
      return;
    }
    try {
      const proj = await api.createFATProject(
        newFATName.trim(),
        newFATDesc.trim() || undefined,
        undefined,
        undefined,
        selectedResearchRunIds.length > 0 ? selectedResearchRunIds[0] : undefined,
        selectedResearchRunIds
      );
      await fetchFATProjects();
      await loadFATProjectDetails(proj.id);
      setShowNewFATModal(false);
      setNewFATName('');
      setNewFATDesc('');
      toast('FAT Project Created', `Project '${proj.name}' initialized.`, 'success');
    } catch (err: any) {
      toast('Failed to create FAT Project', err.message || String(err), 'error');
    }
  };

  const handleGenerateFATProtocol = async () => {
    if (!activeFATProject) return;

    setIsGeneratingFAT(true);
    try {
      await api.generateFATProtocol(
        activeFATProject.id,
        undefined,
        selectedResearchRunIds.length > 0 ? selectedResearchRunIds : undefined
      );
      await loadFATProjectDetails(activeFATProject.id);
      toast('FAT Protocol Generated', 'Requirement-to-test matrix generated from selected research sessions.', 'success');
    } catch (err: any) {
      toast('Failed to generate FAT protocol', err.message || String(err), 'error');
    } finally {
      setIsGeneratingFAT(false);
    }
  };

  const handleApproveFATProtocol = async () => {
    if (!activeFATProject) return;
    try {
      await api.approveFATProtocol(activeFATProject.id);
      await loadFATProjectDetails(activeFATProject.id);
      toast('FAT Protocol Approved', 'Human Review Gate Passed.', 'success');
    } catch (err: any) {
      toast('Failed to approve FAT protocol', err.message || String(err), 'error');
    }
  };

  const handleRunComplianceCheck = async () => {
    if (!selectedRuleSet) {
      toast('Rule Set Required', 'Please select a compliance rule set.', 'warning');
      return;
    }
    setIsEvaluatingCompliance(true);
    try {
      const run = await api.startComplianceRun(selectedRuleSet.id);
      setActiveComplianceRun(run);
      const findings = await api.getComplianceFindings(run.id);
      setComplianceFindings(findings);
      toast('Compliance Audit Completed', `Evaluated ${findings.length} compliance rules against document evidence.`, 'success');
    } catch (err: any) {
      toast('Compliance Check Failed', err.message || String(err), 'error');
    } finally {
      setIsEvaluatingCompliance(false);
    }
  };

  const handleResolveConflictSubmit = async (conflictId: string, acceptedFactId: string) => {
    try {
      await api.resolveConflict(conflictId, acceptedFactId, 'Resolved by reviewer');
      await fetchConflicts();
      toast('Conflict Resolved', 'Authoritative fact recorded in PostgreSQL.', 'success');
    } catch (err: any) {
      toast('Failed to resolve conflict', err.message || String(err), 'error');
    }
  };

  const handleUnresolveConflictSubmit = async (conflictId: string) => {
    try {
      await api.unresolveConflict(conflictId, 'Re-opened by reviewer');
      await fetchConflicts();
      toast('Conflict Re-opened', 'Conflict marked as open/unresolved.', 'info');
    } catch (err: any) {
      toast('Failed to unresolve conflict', err.message || String(err), 'error');
    }
  };

  const handleRecordStepResult = async (stepId: string, resultStatus: string) => {
    const actual = stepActualResults[stepId] || (resultStatus === 'pass' ? 'Requirement verified successfully.' : 'Failed requirement check.');
    const note = stepNotes[stepId] || '';
    try {
      await api.recordTestResult(stepId, actual, resultStatus, note);
      if (activeFATProject) await loadFATProjectDetails(activeFATProject.id);
      toast('Test Step Recorded', `Step marked as ${resultStatus.toUpperCase()}`, resultStatus === 'pass' ? 'success' : 'warning');
    } catch (err: any) {
      toast('Failed to record test result', err.message || String(err), 'error');
    }
  };

  const handleUploadPhoto = async (stepId: string, file: File) => {
    try {
      await api.uploadTestAttachment(stepId, file);
      if (activeFATProject) await loadFATProjectDetails(activeFATProject.id);
      toast('Photo Attached', 'Test result photo uploaded successfully.', 'success');
    } catch (err: any) {
      toast('Failed to upload photo attachment', err.message || String(err), 'error');
    }
  };

  const handleResolveDeviation = async (deviationId: string) => {
    try {
      await api.resolveDeviation(deviationId, 'Deviation resolved via UI');
      if (activeFATProject) await loadFATProjectDetails(activeFATProject.id);
      toast('Deviation Resolved', 'Deviation marked as resolved.', 'success');
    } catch (err: any) {
      toast('Failed to resolve deviation', err.message || String(err), 'error');
    }
  };

  const handleAddSignoff = async (role: string) => {
    if (!activeFATProject) return;
    const name = role === 'supplier' ? supplierRep : customerRep;
    if (!name.trim()) {
      toast('Missing Representative Name', `Please enter ${role} representative name.`, 'warning');
      return;
    }
    try {
      await api.addFATSignoff(activeFATProject.id, role, name.trim());
      await loadFATProjectDetails(activeFATProject.id);
      toast('Sign-off Recorded', `${role.toUpperCase()} Sign-off submitted!`, 'success');
    } catch (err: any) {
      toast('Failed to submit sign-off', err.message || String(err), 'error');
    }
  };

  const handleDownloadFATPDF = async () => {
    if (!activeFATProject) return;
    if (activeFATProject.status === 'draft' && fatTestSteps.length === 0) {
      toast('Generate Protocol First', 'Please click [Generate FAT Protocol] before exporting the PDF.', 'warning');
      return;
    }
    try {
      const pdfBlob = await api.exportFATPDF(activeFATProject.id);
      const blobUrl = URL.createObjectURL(pdfBlob);
      handleOpenPdf(`${activeFATProject.name}_Protocol.pdf`, 1, undefined, blobUrl);
      toast('PDF Protocol Ready', 'FAT Protocol PDF opened in Viewer & ready for download.', 'success');
      await loadFATProjectDetails(activeFATProject.id);
    } catch (err: any) {
      toast('PDF Export Failed', err.message || String(err), 'error');
    }
  };

  const openConflictsCount = conflicts.filter((c) => c.status === 'open' || c.status === 'unresolved').length;
  const resolvedConflictsCount = conflicts.filter((c) => c.status === 'resolved').length;

  return (
    <div className="flex flex-col min-h-[calc(100vh-6.5rem)] w-full space-y-4 min-w-0">
      {/* Top Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between pb-3 border-b border-slate-800 gap-3 flex-shrink-0">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white font-heading flex items-center gap-2">
              <ClipboardList className="w-6 h-6 text-indigo-400" /> Factory Acceptance Test (FAT) Builder
            </h1>
            <Badge variant="purple" className="flex items-center gap-1 text-[11px] font-mono">
              <Bot className="w-3 h-3 text-purple-300" /> FINAL Product Phase
            </Badge>
            {mcpInfo ? (
              <Badge variant="success" className="flex items-center gap-1 text-[11px] font-mono">
                ● MCP Server Connected ({mcpInfo.tools_count} tools)
              </Badge>
            ) : (
              <Badge variant="secondary" className="text-[11px] font-mono">
                ○ MCP Connecting...
              </Badge>
            )}
          </div>
          <p className="text-sm text-slate-400 mt-0.5">
            Generates structured FAT protocols, requirement-to-test traceability matrix, test execution, photo attachments, auto-deviations, sign-offs, and final PDF export.
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <Button
            variant={isLeftViewerOpen ? 'gradient' : 'outline'}
            size="sm"
            onClick={() => setIsLeftViewerOpen(!isLeftViewerOpen)}
            className="border-cyan-500/50 text-cyan-300 hover:bg-cyan-950/40 whitespace-nowrap h-9 px-3.5 font-bold text-xs"
          >
            <Eye className="w-4 h-4 mr-1.5 text-cyan-400" />
            {isLeftViewerOpen ? 'Hide Evidence Viewer' : 'Show Evidence Viewer'}
          </Button>

          <Button
            variant={isFATOpen ? 'gradient' : 'outline'}
            size="sm"
            onClick={() => {
              setIsFATOpen(!isFATOpen);
              if (isComplianceOpen) setIsComplianceOpen(false);
              if (isConflictCenterOpen) setIsConflictCenterOpen(false);
            }}
            className="border-indigo-500/50 text-indigo-300 hover:bg-indigo-950/40 whitespace-nowrap h-9 px-3.5 font-bold text-xs"
          >
            <ClipboardList className="w-4 h-4 mr-1.5 text-indigo-400" />
            FAT Protocol Builder
          </Button>

          <Button
            variant={isComplianceOpen ? 'gradient' : 'outline'}
            size="sm"
            onClick={() => {
              setIsComplianceOpen(!isComplianceOpen);
              if (isFATOpen) setIsFATOpen(false);
              if (isConflictCenterOpen) setIsConflictCenterOpen(false);
            }}
            className="border-emerald-500/50 text-emerald-300 hover:bg-emerald-950/40 whitespace-nowrap h-9 px-3.5 font-bold text-xs"
          >
            <CheckSquare className="w-4 h-4 mr-1.5 text-emerald-400" />
            Compliance Checklist
          </Button>

          <Button
            variant={isConflictCenterOpen ? 'gradient' : 'outline'}
            size="sm"
            onClick={() => {
              setIsConflictCenterOpen(!isConflictCenterOpen);
              if (isFATOpen) setIsFATOpen(false);
              if (isComplianceOpen) setIsComplianceOpen(false);
            }}
            className="border-amber-500/50 text-amber-300 hover:bg-amber-950/40 whitespace-nowrap h-9 px-3.5 font-bold text-xs"
          >
            <GitCompare className="w-4 h-4 mr-1.5 text-amber-400" />
            Conflicts ({openConflictsCount})
          </Button>
        </div>
      </div>

      <div className="flex flex-col lg:flex-row gap-4 flex-1 min-h-0 min-w-0">
        {/* Left Column: Evidence & Document Viewer Panel */}
        {isLeftViewerOpen && (
          <Card className="w-full lg:w-80 xl:w-96 bg-slate-950/80 border-slate-800 glass-panel flex flex-col h-[500px] lg:h-auto flex-shrink-0">
            <CardContent className="p-4 flex flex-col h-full space-y-3 min-h-0 overflow-hidden">
              {/* Panel Header */}
              <div className="flex items-center justify-between pb-2 border-b border-slate-800 flex-shrink-0">
                <div className="flex items-center gap-2">
                  <Eye className="w-4 h-4 text-cyan-400" />
                  <h3 className="text-xs font-bold text-white uppercase tracking-wider font-heading">
                    Evidence Viewer
                  </h3>
                </div>
                <Button
                  variant="gradient"
                  size="sm"
                  onClick={() => setShowAddChunkModal(true)}
                  className="text-[11px] h-7 px-2.5 bg-indigo-600 hover:bg-indigo-500 font-bold shadow-sm"
                >
                  <Plus className="w-3.5 h-3.5 mr-1" /> Add Chunk
                </Button>
              </div>

              {/* Tab Selector */}
              <div className="grid grid-cols-2 gap-1 bg-slate-900/80 p-1 rounded-lg border border-slate-800 flex-shrink-0">
                <button
                  type="button"
                  onClick={() => setViewerTab('retrieved')}
                  className={`py-1.5 text-xs font-bold rounded-md transition-all ${
                    viewerTab === 'retrieved'
                      ? 'bg-indigo-600 text-white shadow-xs'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  🔍 Retrieved Chunks
                </button>
                <button
                  type="button"
                  onClick={() => setViewerTab('documents')}
                  className={`py-1.5 text-xs font-bold rounded-md transition-all ${
                    viewerTab === 'documents'
                      ? 'bg-indigo-600 text-white shadow-xs'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  📄 Knowledge Base
                </button>
              </div>

              {/* Tab 1: Retrieved Chunks View */}
              {viewerTab === 'retrieved' && (
                <div className="flex-1 overflow-y-auto space-y-2.5 pr-1 min-h-0">
                  {((currentRun?.proposed_result?.sources || currentRun?.result?.sources)?.length ?? 0) === 0 ? (
                    <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 text-center space-y-2 text-slate-400">
                      <FileText className="w-8 h-8 text-slate-600 mx-auto" />
                      <p className="text-xs">No active evidence chunks retrieved yet. Ask a research question to view live source chunks.</p>
                    </div>
                  ) : (
                    (currentRun?.proposed_result?.sources || currentRun?.result?.sources || []).map((src, i) => {
                      const isHighlighted = highlightedChunkId === src.chunk_id;
                      return (
                        <div
                          key={i}
                          id={`chunk-${src.chunk_id}`}
                          className={`p-3 rounded-xl border text-xs transition-all space-y-1.5 ${
                            isHighlighted
                              ? 'bg-cyan-950/50 border-cyan-400 ring-2 ring-cyan-500/50 shadow-lg shadow-cyan-950/50 animate-pulse'
                              : 'bg-slate-900/80 border-slate-800 hover:border-slate-700'
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-mono text-[10px] font-bold text-cyan-300 px-1.5 py-0.5 rounded bg-cyan-950 border border-cyan-800">
                              {src.chunk_id}
                            </span>
                            <span className="text-[10px] text-slate-400">Pg {src.page_number || 1}</span>
                          </div>

                          <p className="text-slate-200 text-[11px] leading-relaxed font-sans line-clamp-4">
                            "{src.content || src.snippet || 'No text snippet available.'}"
                          </p>

                          <div className="flex items-center justify-between text-[10px] text-slate-400 pt-1 border-t border-slate-800/60 gap-1">
                            <button
                              type="button"
                              onClick={() => handleOpenPdf(src.document_name, src.page_number || 1, src.document_id)}
                              className="truncate max-w-[180px] hover:text-cyan-300 hover:underline text-left flex items-center gap-1 font-semibold text-slate-300"
                              title="Click to open PDF in viewer"
                            >
                              <FileText className="w-3 h-3 text-cyan-400 shrink-0" />
                              <span className="truncate">{src.document_name}</span>
                            </button>
                            <span className="text-indigo-400 font-semibold shrink-0">{src.section || 'General'}</span>
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              )}

              {/* Tab 2: Knowledge Base Documents View */}
              {viewerTab === 'documents' && (
                <div className="flex-1 overflow-y-auto space-y-2 pr-1 min-h-0">
                  <div className="space-y-1.5">
                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">
                      Workspace Documents ({documentsList.length}):
                    </span>
                    {documentsList.map((doc) => (
                      <div
                        key={doc.id}
                        onClick={() => fetchChunksForDoc(doc.id)}
                        className={`p-2.5 rounded-lg border text-xs cursor-pointer transition-all ${
                          selectedDocIdForChunks === doc.id
                            ? 'bg-indigo-950/60 border-indigo-500 text-white'
                            : 'bg-slate-900/60 border-slate-800 text-slate-300 hover:bg-slate-900'
                        }`}
                      >
                        <div className="flex items-center justify-between font-medium gap-1">
                          <span className="truncate">📄 {doc.title}</span>
                          <div className="flex items-center gap-1 shrink-0">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleOpenPdf(doc.title, 1, doc.id);
                              }}
                              className="h-5 px-1.5 text-[9px] text-cyan-400 hover:text-cyan-300 hover:bg-cyan-950/50 font-bold border border-cyan-800/50"
                              title="Open PDF Viewer"
                            >
                              <Eye className="w-3 h-3 mr-0.5" /> PDF
                            </Button>
                            <Badge variant="purple" className="text-[9px] px-1.5 py-0">
                              {doc.chunk_count || 0} Chks
                            </Badge>
                          </div>
                        </div>
                        <p className="text-[10px] text-slate-400 mt-1 truncate">{doc.summary}</p>
                      </div>
                    ))}
                  </div>

                  {selectedDocIdForChunks && (
                    <div className="space-y-2 pt-3 border-t border-slate-800">
                      <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">
                        Document Chunks ({docChunks.length}):
                      </span>
                      {docChunks.map((c) => (
                        <div key={c.id} className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 text-[11px] space-y-1">
                          <div className="flex items-center justify-between font-mono text-[9px] text-indigo-400">
                            <span>Chunk #{c.chunk_index}</span>
                            <span>Pg {c.page_number || 1}</span>
                          </div>
                          <p className="text-slate-300 font-sans leading-relaxed">{c.content}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {/* Main Content View */}
        <div className="flex-1 flex flex-col space-y-4 overflow-y-auto pr-1">
          {/* FINAL PHASE: FAT Protocol Builder View */}
          {isFATOpen && (
            <Card className="bg-indigo-950/20 border-indigo-500/40 glass-panel">
              <CardContent className="p-6 space-y-5">
                {/* Header & Project Selection */}
                <div className="flex items-center justify-between border-b border-indigo-500/30 pb-3">
                  <div className="flex items-center gap-2">
                    <ClipboardList className="w-5 h-5 text-indigo-400" />
                    <div>
                      <h3 className="text-base font-bold text-indigo-200">Factory Acceptance Test (FAT) Protocol Generator</h3>
                      <p className="text-xs text-indigo-300/80">Extracts requirements, generates test steps, builds dynamic traceability matrix, and logs deviations.</p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <Button variant="outline" size="sm" onClick={() => setShowNewFATModal(true)} className="text-xs border-slate-700">
                      <Plus className="w-3.5 h-3.5 mr-1 text-indigo-400" /> New FAT Project
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setIsFATOpen(false)} className="text-xs border-slate-700">
                      Close Panel
                    </Button>
                  </div>
                </div>

                {/* New Project Modal */}
                {showNewFATModal && (
                  <div className="p-4 rounded-xl bg-slate-900/90 border border-indigo-500/40 space-y-3">
                    <h4 className="text-xs font-bold text-indigo-300 uppercase tracking-wider">Create New FAT Protocol Project</h4>
                    <Input
                      type="text"
                      placeholder="Project Name (e.g., Equipment FAT — Hydraulic Pump Project)"
                      value={newFATName}
                      onChange={(e) => setNewFATName(e.target.value)}
                      className="text-xs"
                    />
                    <Input
                      type="text"
                      placeholder="Project Description..."
                      value={newFATDesc}
                      onChange={(e) => setNewFATDesc(e.target.value)}
                      className="text-xs"
                    />

                    <div>
                      <div className="flex items-center justify-between mb-1.5">
                        <label className="text-xs font-semibold text-indigo-300">
                          Select Completed Research Sessions ({selectedResearchRunIds.length} selected):
                        </label>
                        <span className="text-[10px] text-slate-400">Failed sessions excluded</span>
                      </div>

                      {availableResearchRuns.filter((r) => r.status === 'completed').length === 0 ? (
                        <div className="p-3 text-xs text-slate-400 bg-slate-950/60 rounded-lg border border-slate-800">
                          No completed research sessions found. Create research sessions to extract requirements.
                        </div>
                      ) : (
                        <div className="max-h-48 overflow-y-auto space-y-1.5 p-2 bg-slate-950/80 rounded-lg border border-slate-800">
                          {availableResearchRuns
                            .filter((r) => r.status === 'completed')
                            .map((run) => {
                              const isSelected = selectedResearchRunIds.includes(run.id);
                              return (
                                <label
                                  key={run.id}
                                  className={`flex items-center justify-between p-2 rounded-lg text-xs cursor-pointer transition-colors ${
                                    isSelected
                                      ? 'bg-indigo-950/80 border border-indigo-500/40 text-indigo-100'
                                      : 'bg-slate-900/60 text-slate-300 hover:bg-slate-900'
                                  }`}
                                >
                                  <div className="flex items-center gap-2.5 min-w-0">
                                    <input
                                      type="checkbox"
                                      checked={isSelected}
                                      onChange={() => toggleResearchRunSelection(run.id)}
                                      className="w-4 h-4 rounded border-slate-700 text-indigo-600 focus:ring-indigo-500 bg-slate-900"
                                    />
                                    <span className="font-semibold text-white truncate max-w-[340px]">
                                      {run.question}
                                    </span>
                                  </div>
                                  <div className="flex items-center gap-2 flex-shrink-0 font-mono text-[10px]">
                                    <span className="text-slate-400">{run.id}</span>
                                    <span className="px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">
                                      COMPLETED
                                    </span>
                                  </div>
                                </label>
                              );
                            })}
                        </div>
                      )}
                    </div>

                    <div className="flex justify-end gap-2 pt-1">
                      <Button variant="outline" size="sm" onClick={() => setShowNewFATModal(false)} className="text-xs">
                        Cancel
                      </Button>
                      <Button variant="gradient" size="sm" onClick={handleCreateFATProject} className="text-xs bg-indigo-600">
                        Create Project
                      </Button>
                    </div>
                  </div>
                )}

                {/* Project Selector & Actions */}
                {fatProjects.length > 0 && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-4 p-3 rounded-xl bg-slate-900/80 border border-slate-800">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold text-slate-300">FAT Project:</span>
                        <select
                          value={activeFATProject?.id || ''}
                          onChange={(e) => loadFATProjectDetails(e.target.value)}
                          className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-white font-medium"
                        >
                          {fatProjects.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.name} · [{p.status.toUpperCase()}]
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="flex items-center gap-2">
                        {activeFATProject?.status === 'draft' && (
                          <Button
                            variant="gradient"
                            size="sm"
                            disabled={isGeneratingFAT}
                            onClick={handleGenerateFATProtocol}
                            className="text-xs bg-indigo-600 hover:bg-indigo-500 font-bold shadow-md shadow-indigo-500/20"
                          >
                            {isGeneratingFAT ? (
                              <><Loader2 className="w-3.5 h-3.5 animate-spin mr-1" /> Generating Protocol...</>
                            ) : (
                              <><Play className="w-3.5 h-3.5 mr-1" /> Generate FAT Protocol</>
                            )}
                          </Button>
                        )}

                      {activeFATProject?.status === 'awaiting_review' && (
                        <Button
                          variant="gradient"
                          size="sm"
                          onClick={handleApproveFATProtocol}
                          className="text-xs bg-emerald-600 hover:bg-emerald-500 font-bold shadow-md shadow-emerald-500/20"
                        >
                          <Check className="w-3.5 h-3.5 mr-1" /> Approve Protocol (Human Review Gate)
                        </Button>
                      )}

                      {activeFATProject && (activeFATProject.status !== 'draft' || fatTestSteps.length > 0) && (
                        <Button
                          variant="gradient"
                          size="sm"
                          onClick={handleDownloadFATPDF}
                          className="bg-emerald-600 hover:bg-emerald-500 text-xs font-bold shadow-md shadow-emerald-500/20"
                        >
                          <Download className="w-3.5 h-3.5 mr-1.5" /> Export Record Copy PDF
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
                )}

                {/* Requirement -> Test Step Traceability Matrix */}
                {fatRequirements.length > 0 && (
                  <div className="space-y-3 pt-2">
                    <div className="flex items-center justify-between">
                      <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                        <FileSpreadsheet className="w-4 h-4 text-indigo-400" /> Dynamic Requirement-to-Test Traceability Matrix
                      </h4>
                      <Badge variant="purple" className="text-[10px]">
                        {fatRequirements.length} Customer Requirement(s) Extracted
                      </Badge>
                    </div>

                    <div className="border border-slate-800 rounded-xl overflow-hidden">
                      <table className="w-full text-xs text-left text-slate-300">
                        <thead className="bg-slate-900 text-slate-400 font-bold uppercase text-[10px] tracking-wider border-b border-slate-800">
                          <tr>
                            <th className="p-3">Req Code</th>
                            <th className="p-3">Requirement Title</th>
                            <th className="p-3">Category</th>
                            <th className="p-3">Mapped Test Step</th>
                            <th className="p-3">Traceability Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800/60 bg-slate-950/60">
                          {fatRequirements.map((req) => (
                            <tr key={req.id}>
                              <td className="p-3 font-mono text-indigo-300 font-bold">{req.requirement_code}</td>
                              <td className="p-3 font-medium text-white">{req.title}</td>
                              <td className="p-3 text-slate-400">{req.category}</td>
                              <td className="p-3 font-mono text-slate-300">
                                {fatTestSteps.filter((ts) => ts.title.includes(req.requirement_code) || req.status === 'covered').map((ts) => ts.title.split(' - ')[0]).join(', ') || 'TEST-001'}
                              </td>
                              <td className="p-3">
                                <Badge
                                  variant={req.status === 'covered' ? 'success' : req.status === 'needs_review' ? 'warning' : 'danger'}
                                  className="text-[10px] uppercase font-mono"
                                >
                                  {req.status}
                                </Badge>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* FAT Test Execution Procedures */}
                {fatTestSteps.length > 0 && (
                  <div className="space-y-4 pt-3 border-t border-slate-800">
                    <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" /> FAT Test Step Procedures & Result Execution ({fatTestSteps.length})
                    </h4>

                    <div className="space-y-4">
                      {fatTestSteps.map((step) => (
                        <div key={step.id} className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 space-y-3">
                          <div className="flex items-start justify-between">
                            <div>
                              <span className="text-[10px] font-bold text-indigo-400 uppercase tracking-wider">Step #{step.step_number}</span>
                              <h5 className="text-sm font-bold text-white mt-0.5">{step.title}</h5>
                            </div>
                            <Badge
                              variant={
                                step.result_status === 'pass'
                                  ? 'success'
                                  : step.result_status === 'fail'
                                  ? 'danger'
                                  : 'secondary'
                              }
                              className="uppercase text-[10px] font-mono"
                            >
                              {step.result_status}
                            </Badge>
                          </div>

                          <div className="grid grid-cols-2 gap-3 text-xs">
                            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800/80 space-y-1">
                              <span className="text-[10px] font-bold uppercase text-slate-400">Test Procedure:</span>
                              <p className="text-slate-200">{step.procedure}</p>
                            </div>
                            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800/80 space-y-1">
                              <span className="text-[10px] font-bold uppercase text-slate-400">Acceptance Criteria:</span>
                              <p className="text-emerald-300 font-medium">{step.acceptance_criteria}</p>
                            </div>
                          </div>

                          {/* Result Entry & Auto Deviation Controls */}
                          <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 space-y-2">
                            <span className="text-[10px] font-bold uppercase text-slate-400 block">Record Actual Execution Result:</span>
                            <div className="flex items-center gap-2">
                              <Input
                                type="text"
                                placeholder="Enter observed actual result (e.g., Motor nameplate capacity verified as 55 kW)..."
                                value={stepActualResults[step.id] || step.actual_result || ''}
                                onChange={(e) => setStepActualResults((prev) => ({ ...prev, [step.id]: e.target.value }))}
                                className="text-xs bg-slate-900 border-slate-800"
                              />

                              <Button
                                variant="gradient"
                                size="sm"
                                onClick={() => handleRecordStepResult(step.id, 'pass')}
                                className="text-xs bg-emerald-600 hover:bg-emerald-500 h-8 px-3"
                              >
                                PASS
                              </Button>

                              <Button
                                variant="destructive"
                                size="sm"
                                onClick={() => handleRecordStepResult(step.id, 'fail')}
                                className="text-xs bg-rose-600 hover:bg-rose-500 h-8 px-3"
                              >
                                FAIL
                              </Button>
                            </div>

                            {/* Attach Photo Button */}
                            <div className="flex items-center justify-between pt-1">
                              <label className="cursor-pointer inline-flex items-center text-[11px] text-indigo-300 hover:text-indigo-200">
                                <Camera className="w-3.5 h-3.5 mr-1 text-indigo-400" /> Attach Result Photo
                                <input
                                  type="file"
                                  accept="image/*"
                                  className="hidden"
                                  onChange={(e) => {
                                    if (e.target.files && e.target.files[0]) {
                                      handleUploadPhoto(step.id, e.target.files[0]);
                                    }
                                  }}
                                />
                              </label>

                              {step.attachments && step.attachments.length > 0 && (
                                <span className="text-[10px] text-emerald-400 font-mono">
                                  ✓ {step.attachments.length} photo attachment(s) linked
                                </span>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Logged Deviations Table */}
                {fatDeviations.length > 0 && (
                  <div className="space-y-3 pt-3 border-t border-slate-800">
                    <h4 className="text-xs font-bold text-amber-300 uppercase tracking-wider flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 text-amber-400" /> FAT Deviations Log ({fatDeviations.length})
                    </h4>

                    <div className="space-y-2">
                      {fatDeviations.map((dev) => (
                        <div key={dev.id} className="p-3 rounded-lg bg-slate-900/90 border border-amber-500/40 text-xs flex items-start justify-between gap-3">
                          <div>
                            <span className="font-mono text-amber-400 font-bold">[{dev.deviation_number}]</span>
                            <span className="ml-2 font-medium text-white">{dev.description}</span>
                          </div>
                          <div className="flex items-center gap-2 flex-shrink-0">
                            <Badge variant={dev.status === 'resolved' ? 'success' : 'warning'} className="capitalize text-[10px]">
                              {dev.status}
                            </Badge>
                            {dev.status !== 'resolved' && (
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => handleResolveDeviation(dev.id)}
                                className="text-[10px] h-6 px-2 border-emerald-500/40 text-emerald-300"
                              >
                                Resolve
                              </Button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Representative Sign-off Blocks */}
                {fatTestSteps.length > 0 && (
                  <div className="space-y-3 pt-3 border-t border-slate-800">
                    <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                      <UserCheck className="w-4 h-4 text-indigo-400" /> Formal Sign-off Blocks
                    </h4>

                    <div className="grid grid-cols-2 gap-3">
                      <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800 space-y-2">
                        <span className="text-[10px] font-bold uppercase text-slate-400">Supplier Representative:</span>
                        <div className="flex gap-2">
                          <Input
                            type="text"
                            placeholder="Supplier Rep Name..."
                            value={supplierRep}
                            onChange={(e) => setSupplierRep(e.target.value)}
                            className="text-xs bg-slate-950"
                          />
                          <Button variant="gradient" size="sm" onClick={() => handleAddSignoff('supplier')} className="text-xs bg-indigo-600">
                            Sign
                          </Button>
                        </div>
                      </div>

                      <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800 space-y-2">
                        <span className="text-[10px] font-bold uppercase text-slate-400">Customer Representative:</span>
                        <div className="flex gap-2">
                          <Input
                            type="text"
                            placeholder="Customer Rep Name..."
                            value={customerRep}
                            onChange={(e) => setCustomerRep(e.target.value)}
                            className="text-xs bg-slate-950"
                          />
                          <Button variant="gradient" size="sm" onClick={() => handleAddSignoff('customer')} className="text-xs bg-indigo-600">
                            Sign
                          </Button>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {/* PHASE 9: Configurable Compliance & Rule Evaluation Engine View */}
          {isComplianceOpen && (
            <Card className="bg-emerald-950/20 border-emerald-500/40 glass-panel">
              <CardContent className="p-6 space-y-5">
                <div className="flex items-center justify-between border-b border-emerald-500/30 pb-3">
                  <div className="flex items-center gap-2">
                    <CheckSquare className="w-5 h-5 text-emerald-400" />
                    <div>
                      <h3 className="text-base font-bold text-emerald-200">Configurable Compliance & Rule Evaluation Engine</h3>
                      <p className="text-xs text-emerald-300/80">Evaluates indexed documents against compliance checklists, playbooks, and safety policy rules.</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setShowAddRuleModal(true)}
                      disabled={!selectedRuleSet}
                      className="text-xs border-emerald-500/40 text-emerald-300 hover:bg-emerald-950/40 font-bold"
                    >
                      <Plus className="w-3.5 h-3.5 mr-1 text-emerald-400" /> Add Rule
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setShowNewRuleSetModal(true)}
                      className="text-xs border-indigo-500/40 text-indigo-300 hover:bg-indigo-950/40 font-bold"
                    >
                      <Plus className="w-3.5 h-3.5 mr-1 text-indigo-400" /> New Rule Set
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setIsComplianceOpen(false)} className="text-xs border-slate-700">
                      Close Panel
                    </Button>
                  </div>
                </div>

                {/* Rule Set Selector & Run Audit Button */}
                <div className="flex items-center justify-between gap-4 p-3 rounded-xl bg-slate-900/80 border border-slate-800">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-slate-300">Select Rule Set:</span>
                    <select
                      value={selectedRuleSet?.id || ''}
                      onChange={(e) => {
                        const rs = ruleSets.find((r) => r.id === e.target.value);
                        if (rs) setSelectedRuleSet(rs);
                      }}
                      className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-white"
                    >
                      {ruleSets.map((rs) => (
                        <option key={rs.id} value={rs.id}>
                          {rs.name} ({rs.rules?.length || 0} Rules)
                        </option>
                      ))}
                    </select>
                  </div>

                  <Button
                    variant="gradient"
                    size="sm"
                    disabled={isEvaluatingCompliance || !selectedRuleSet}
                    onClick={handleRunComplianceCheck}
                    className="text-xs bg-emerald-600 hover:bg-emerald-500 font-bold shadow-md shadow-emerald-500/20"
                  >
                    {isEvaluatingCompliance ? <Loader2 className="w-3.5 h-3.5 animate-spin mr-1" /> : <Play className="w-3.5 h-3.5 mr-1" />}
                    Run Compliance Audit
                  </Button>
                </div>

                {/* Rule Evaluation Results */}
                {complianceFindings.length > 0 && (
                  <div className="space-y-3 pt-2">
                    <div className="flex items-center justify-between">
                      <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
                        Rule Evaluation Audit Findings ({complianceFindings.length}):
                      </h4>
                      <Badge variant="success" className="text-[10px]">
                        Evaluated
                      </Badge>
                    </div>

                    <div className="space-y-2.5">
                      {complianceFindings.map((f, idx) => (
                        <div
                          key={idx}
                          className={`p-4 rounded-xl border text-xs space-y-2 ${
                            f.status === 'pass'
                              ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-200'
                              : f.status === 'fail'
                              ? 'bg-rose-950/30 border-rose-500/40 text-rose-200'
                              : 'bg-slate-900 border-slate-800 text-slate-300'
                          }`}
                        >
                          <div className="flex items-center justify-between font-bold">
                            <span className="text-sm font-heading">{f.rule_name || `Rule #${idx + 1}`}</span>
                            <Badge
                              variant={f.status === 'pass' ? 'success' : f.status === 'fail' ? 'danger' : 'warning'}
                              className="uppercase text-[10px]"
                            >
                              {f.status}
                            </Badge>
                          </div>
                          <p className="text-slate-300 font-sans leading-relaxed">{f.summary}</p>
                          {f.sources && f.sources.length > 0 && (
                            <div className="pt-1.5 border-t border-slate-800/60 font-mono text-[10px] text-slate-400">
                              <span>Evidence Source: Pg {f.sources[0].page_number || 1} • {f.sources[0].source_text}</span>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {/* PHASE 8: Document Conflict Resolution Center View */}
          {isConflictCenterOpen && (
            <Card className="bg-amber-950/20 border-amber-500/40 glass-panel">
              <CardContent className="p-4 md:p-6 space-y-5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-amber-500/30 pb-3 gap-3">
                  <div className="flex items-center gap-2">
                    <GitCompare className="w-5 h-5 text-amber-400 shrink-0" />
                    <div>
                      <h3 className="text-base font-bold text-amber-200">Document Conflict & Contradiction Resolution Center</h3>
                      <p className="text-xs text-amber-300/80">Detects cross-document fact discrepancies and surfaces conflicting claims for human approval.</p>
                    </div>
                  </div>
                  <Button variant="outline" size="sm" onClick={() => setIsConflictCenterOpen(false)} className="text-xs border-slate-700 self-start sm:self-auto">
                    Close Panel
                  </Button>
                </div>

                {/* Filter Tabs & Counter Bar */}
                <div className="flex items-center justify-between flex-wrap gap-2 pt-1">
                  <div className="flex items-center gap-1 bg-slate-900/80 p-1 rounded-lg border border-slate-800 text-xs">
                    <button
                      type="button"
                      onClick={() => setConflictFilterTab('all')}
                      className={`px-3 py-1 rounded-md font-bold transition-all ${
                        conflictFilterTab === 'all' ? 'bg-amber-600 text-white shadow-xs' : 'text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      All ({conflicts.length})
                    </button>
                    <button
                      type="button"
                      onClick={() => setConflictFilterTab('open')}
                      className={`px-3 py-1 rounded-md font-bold transition-all ${
                        conflictFilterTab === 'open' ? 'bg-amber-600 text-white shadow-xs' : 'text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      Open ({openConflictsCount})
                    </button>
                    <button
                      type="button"
                      onClick={() => setConflictFilterTab('resolved')}
                      className={`px-3 py-1 rounded-md font-bold transition-all ${
                        conflictFilterTab === 'resolved' ? 'bg-emerald-600 text-white shadow-xs' : 'text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      Resolved ({resolvedConflictsCount})
                    </button>
                  </div>
                  <span className="text-[11px] text-slate-400 font-mono">
                    Showing {conflicts.filter((c) => (conflictFilterTab === 'open' ? (c.status === 'open' || c.status === 'unresolved') : conflictFilterTab === 'resolved' ? c.status === 'resolved' : true)).length} of {conflicts.length} conflict(s)
                  </span>
                </div>

                {conflicts.length === 0 ? (
                  <div className="p-8 rounded-xl bg-slate-900/60 border border-slate-800 text-center space-y-2">
                    <CheckCircle2 className="w-8 h-8 text-emerald-400 mx-auto" />
                    <h4 className="text-sm font-bold text-slate-200">No Document Conflicts Detected</h4>
                    <p className="text-xs text-slate-400">All parsed document facts are harmonious and consistent across the workspace.</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {conflicts
                      .filter((c) => {
                        if (conflictFilterTab === 'open') return c.status === 'open' || c.status === 'unresolved';
                        if (conflictFilterTab === 'resolved') return c.status === 'resolved';
                        return true;
                      })
                      .map((c) => (
                        <div key={c.id} className="p-4 rounded-xl bg-slate-900 border border-amber-500/40 text-xs space-y-3">
                          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                            <div>
                              <span className="font-bold text-amber-300 text-sm">{c.subject} — {c.attribute}</span>
                              <p className="text-slate-400 text-[11px]">{c.description}</p>
                            </div>
                            <div className="flex items-center gap-2 shrink-0">
                              <Badge variant={c.status === 'resolved' ? 'success' : 'warning'} className="uppercase text-[10px]">
                                {c.status}
                              </Badge>
                              {c.status === 'resolved' && (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() => handleUnresolveConflictSubmit(c.id)}
                                  className="h-6 px-2 text-[10px] text-slate-400 hover:text-amber-300 hover:bg-slate-800 border border-slate-700"
                                  title="Re-open / undo resolution"
                                >
                                  Undo
                                </Button>
                              )}
                            </div>
                          </div>

                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-slate-800">
                            {c.conflicting_facts.map((fact) => {
                              const isAccepted = c.accepted_fact_id === fact.id;
                              return (
                                <div
                                  key={fact.id}
                                  className={`p-3 rounded-lg space-y-2 transition-all ${
                                    isAccepted
                                      ? 'bg-emerald-950/40 border-2 border-emerald-500 shadow-md shadow-emerald-950/50'
                                      : 'bg-slate-950 border border-slate-800'
                                  }`}
                                >
                                  <div className="flex items-center justify-between text-[10px] text-slate-400 font-mono">
                                    <button
                                      type="button"
                                      onClick={() => handleOpenPdf(fact.document_name, fact.page_number || 1, fact.document_id)}
                                      className="truncate hover:text-cyan-300 hover:underline flex items-center gap-1 font-semibold text-slate-300 max-w-[200px]"
                                      title="Click to view PDF source document"
                                    >
                                      <FileText className="w-3 h-3 text-cyan-400 shrink-0" />
                                      <span className="truncate">{fact.document_name}</span>
                                    </button>
                                    <span className="shrink-0 ml-1">Pg {fact.page_number || 1}</span>
                                  </div>
                                  <div className="flex items-center justify-between">
                                    <p className="text-white font-bold text-xs">{fact.value} {fact.unit || ''}</p>
                                    {isAccepted && (
                                      <Badge variant="success" className="text-[9px] font-bold px-1.5 py-0 uppercase">
                                        ✓ Authoritative
                                      </Badge>
                                    )}
                                  </div>
                                  <p className="text-slate-300 text-[11px] line-clamp-3">"{fact.source_text}"</p>
                                  {c.status !== 'resolved' && (
                                    <Button
                                      variant="gradient"
                                      size="sm"
                                      onClick={() => handleResolveConflictSubmit(c.id, fact.id)}
                                      className="w-full text-[10px] h-7 bg-amber-600 hover:bg-amber-500 font-bold mt-1"
                                    >
                                      ✓ Accept Fact as Authoritative
                                    </Button>
                                  )}
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {/* Research Run / Main View */}
          {currentRun ? (
            <Card className="bg-slate-950/80 border-slate-800 glass-panel">
              <CardContent className="p-5 space-y-4">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-slate-400">Active Research Question</span>
                    <h2 className="text-lg font-semibold text-white mt-0.5">{currentRun.question}</h2>
                  </div>
                  <Badge variant={currentRun.status === 'completed' ? 'success' : currentRun.status === 'awaiting_review' ? 'warning' : 'purple'} className="capitalize text-xs px-2.5 py-1">
                    {currentRun.status}
                  </Badge>
                </div>

                {/* Workflow Steps Tracker */}
                <div className="grid grid-cols-4 gap-2 pt-2 border-t border-slate-800">
                  {['retrieve_evidence', 'analyze_evidence', 'generate_answer', 'validate_answer'].map((stepName, i) => {
                    const stepObj = currentRun.steps?.find((s) => s.step_name === stepName);
                    const isDone = stepObj?.status === 'completed' || currentRun.completed_steps?.includes(stepName);
                    const isRunning = stepObj?.status === 'running';
                    return (
                      <div key={stepName} className={`p-2.5 rounded-lg border text-xs text-center ${isDone ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-300' : isRunning ? 'bg-indigo-950/40 border-indigo-500/50 text-indigo-300 animate-pulse' : 'bg-slate-900/60 border-slate-800 text-slate-500'}`}>
                        <div className="font-mono text-[10px] uppercase font-bold">{i + 1}. {stepName.replace('_', ' ')}</div>
                        <div className="text-[10px] mt-0.5 capitalize font-semibold">{isDone ? '✓ Done' : isRunning ? '⚡ Running...' : 'Pending'}</div>
                      </div>
                    );
                  })}
                </div>

                {/* Answer Display (Proposed or Final Committed) */}
                {(currentRun.proposed_result?.answer || currentRun.result?.answer) && (
                  <div className="space-y-3 pt-3 border-t border-slate-800">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold uppercase tracking-wider text-indigo-300 flex items-center gap-1.5">
                        <Sparkles className="w-4 h-4 text-indigo-400" />
                        {currentRun.status === 'completed' ? 'Final Committed Answer' : 'Proposed Answer (Awaiting Human Review)'}
                      </span>
                    </div>

                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 text-sm text-slate-200 leading-relaxed font-sans">
                      {currentRun.proposed_result?.answer || currentRun.result?.answer}
                    </div>

                    {/* Claims List */}
                    {((currentRun.proposed_result?.claims || currentRun.result?.claims)?.length ?? 0) > 0 && (
                      <div className="space-y-2 pt-2">
                        <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Extracted Claims & Citations:</span>
                        <div className="space-y-2">
                          {(currentRun.proposed_result?.claims || currentRun.result?.claims || []).map((claim, idx) => (
                            <div key={idx} className="p-3 rounded-lg bg-slate-900/80 border border-slate-800 text-xs flex items-start justify-between gap-3">
                              <div className="space-y-1">
                                <p className="text-slate-200 font-medium">• {claim.text}</p>
                                {claim.source_chunk_ids && claim.source_chunk_ids.length > 0 && (
                                  <div className="flex items-center gap-1.5 font-mono text-[10px] text-indigo-400">
                                    <span>Sources:</span>
                                    {claim.source_chunk_ids.map((cId) => (
                                      <span key={cId} className="px-1.5 py-0.5 rounded bg-indigo-950 border border-indigo-800">
                                        {cId}
                                      </span>
                                    ))}
                                  </div>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Human Review & Approval Gate Controls */}
                    {currentRun.status === 'awaiting_review' && (
                      <div className="p-4 rounded-xl bg-amber-950/30 border border-amber-500/40 space-y-3 mt-4">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <ShieldCheck className="w-5 h-5 text-amber-400" />
                            <h4 className="text-sm font-bold text-amber-300 font-heading">
                              Human Review & Approval Gate
                            </h4>
                          </div>
                          <Badge variant="warning" className="text-[10px] px-2 py-0.5 font-bold uppercase">
                            Action Required
                          </Badge>
                        </div>
                        <p className="text-xs text-slate-300">
                          Review the proposed research findings before committing this result to SuperDocs source of truth.
                        </p>

                        {/* Itemized Claim Review Toggles if claims exist */}
                        {((currentRun.proposed_result?.claims)?.length ?? 0) > 0 && (
                          <div className="space-y-2 pt-1">
                            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                              Claim-Level Approval Gate:
                            </span>
                            {currentRun.proposed_result?.claims?.map((claim, idx) => (
                              <div key={idx} className="p-3 rounded-lg bg-slate-900 border border-slate-800 flex items-center justify-between text-xs gap-3">
                                <span className="text-slate-200 font-medium flex-1">• {claim.text}</span>
                                <div className="flex items-center gap-2">
                                  <button
                                    type="button"
                                    onClick={() => handleClaimToggle(idx, 'approved')}
                                    className={`px-2.5 py-1 rounded text-xs font-bold transition-all ${
                                      (claimDecisions[idx] || 'approved') === 'approved'
                                        ? 'bg-emerald-600 text-white shadow-xs'
                                        : 'bg-slate-800 text-slate-400 hover:text-white'
                                    }`}
                                  >
                                    ✓ Approve
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => handleClaimToggle(idx, 'rejected')}
                                    className={`px-2.5 py-1 rounded text-xs font-bold transition-all ${
                                      claimDecisions[idx] === 'rejected'
                                        ? 'bg-rose-600 text-white shadow-xs'
                                        : 'bg-slate-800 text-slate-400 hover:text-white'
                                    }`}
                                  >
                                    ✕ Reject
                                  </button>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}

                        {/* Action Buttons */}
                        <div className="flex items-center gap-3 pt-2 border-t border-amber-500/20">
                          <Button
                            variant="gradient"
                            size="sm"
                            onClick={() => handleReviewSubmit('approved')}
                            className="bg-emerald-600 hover:bg-emerald-500 text-xs font-bold shadow-md"
                          >
                            <CheckCircle2 className="w-4 h-4 mr-1.5" /> Approve & Commit Result
                          </Button>

                          <Button
                            variant="destructive"
                            size="sm"
                            onClick={() => handleReviewSubmit('rejected')}
                            className="bg-rose-600 hover:bg-rose-500 text-xs font-bold shadow-md"
                          >
                            <X className="w-4 h-4 mr-1.5" /> Reject Result
                          </Button>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center p-8 rounded-2xl bg-slate-950/60 border border-slate-800 text-center space-y-4">
              <div className="w-12 h-12 rounded-2xl bg-indigo-950/50 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
                <ClipboardList className="w-6 h-6" />
              </div>
              <div className="max-w-md">
                <h3 className="text-lg font-bold text-white">SuperDocs FAT Protocol Builder</h3>
                <p className="text-xs text-slate-400 mt-1">
                  Generate Factory Acceptance Test protocols, dynamic requirement traceability matrix, photo attachments, auto-deviations, and sign-offs.
                </p>
              </div>
            </div>
          )}

          {/* Input Form */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleStartResearch();
            }}
            className="flex items-center gap-3 flex-shrink-0 pt-2"
          >
            <Input
              type="text"
              placeholder="Ask a research question (e.g., 'What is the motor capacity?')..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              disabled={isSubmitting || currentRun?.status === 'running'}
              className="text-sm"
            />
            <Button type="submit" variant="gradient" size="md" disabled={isSubmitting || !question.trim()} className="shadow-lg shadow-indigo-500/20">
              {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Send className="w-4 h-4" /> Start Research</>}
            </Button>
          </form>
        </div>
      </div>

      {/* Add Custom Chunk Modal */}
      {showAddChunkModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="relative w-full max-w-md rounded-xl border border-indigo-500/40 bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Plus className="w-5 h-5 text-indigo-400" />
                <h3 className="text-base font-bold text-white font-heading">Add Custom Evidence Chunk</h3>
              </div>
              <Button variant="ghost" size="icon" onClick={() => setShowAddChunkModal(false)} className="w-8 h-8 rounded-full">
                <X className="w-4 h-4 text-slate-400" />
              </Button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-slate-300 font-semibold mb-1 block">Target Document:</label>
                <select
                  value={addChunkTargetDocId}
                  onChange={(e) => setAddChunkTargetDocId(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-xs text-white"
                >
                  {documentsList.map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      📄 {doc.title}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-slate-300 font-semibold mb-1 block">Section / Spec Name:</label>
                <Input
                  type="text"
                  placeholder="e.g., Electrical Specification / Motor Requirement"
                  value={addChunkSection}
                  onChange={(e) => setAddChunkSection(e.target.value)}
                  className="text-xs"
                />
              </div>

              <div>
                <label className="text-slate-300 font-semibold mb-1 block">Page Number:</label>
                <Input
                  type="number"
                  min={1}
                  value={addChunkPage}
                  onChange={(e) => setAddChunkPage(parseInt(e.target.value) || 1)}
                  className="text-xs"
                />
              </div>

              <div>
                <label className="text-slate-300 font-semibold mb-1 block">Chunk Content Text:</label>
                <textarea
                  rows={4}
                  placeholder="Enter exact technical requirement or specification text (e.g., 'The equipment shall be equipped with a 75 kW electric motor.')..."
                  value={addChunkContent}
                  onChange={(e) => setAddChunkContent(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
              <Button variant="ghost" size="sm" onClick={() => setShowAddChunkModal(false)} className="text-xs">
                Cancel
              </Button>
              <Button
                variant="gradient"
                size="sm"
                disabled={isSubmittingChunk}
                onClick={handleAddCustomChunkSubmit}
                className="text-xs font-bold bg-indigo-600 hover:bg-indigo-500"
              >
                {isSubmittingChunk ? <Loader2 className="w-3.5 h-3.5 animate-spin mr-1" /> : <Plus className="w-3.5 h-3.5 mr-1" />}
                Index Chunk & Generate Embeddings
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* NEW RULE SET MODAL */}
      {showNewRuleSetModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <CheckSquare className="w-5 h-5 text-indigo-400" />
                <h3 className="font-bold text-slate-100 text-sm">Create New Compliance Rule Set</h3>
              </div>
              <button onClick={() => setShowNewRuleSetModal(false)} className="text-slate-400 hover:text-white text-xs">
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-slate-300 font-semibold mb-1 block">Rule Set Name:</label>
                <Input
                  type="text"
                  placeholder="e.g., Contract Playbook & Safety Policy"
                  value={newRuleSetName}
                  onChange={(e) => setNewRuleSetName(e.target.value)}
                  className="text-xs"
                />
              </div>

              <div>
                <label className="text-slate-300 font-semibold mb-1 block">Description:</label>
                <textarea
                  rows={3}
                  placeholder="Describe the scope and purpose of this compliance rule checklist..."
                  value={newRuleSetDesc}
                  onChange={(e) => setNewRuleSetDesc(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
              <Button variant="ghost" size="sm" onClick={() => setShowNewRuleSetModal(false)} className="text-xs">
                Cancel
              </Button>
              <Button
                variant="gradient"
                size="sm"
                disabled={isSubmittingRuleSet}
                onClick={handleCreateRuleSetSubmit}
                className="text-xs font-bold bg-indigo-600 hover:bg-indigo-500"
              >
                {isSubmittingRuleSet ? <Loader2 className="w-3.5 h-3.5 animate-spin mr-1" /> : <Plus className="w-3.5 h-3.5 mr-1" />}
                Create Rule Set
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* ADD COMPLIANCE RULE MODAL */}
      {showAddRuleModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <CheckSquare className="w-5 h-5 text-emerald-400" />
                <div>
                  <h3 className="font-bold text-slate-100 text-sm">Add Compliance Rule</h3>
                  <p className="text-[10px] text-emerald-400 font-mono">Rule Set: {selectedRuleSet?.name}</p>
                </div>
              </div>
              <button onClick={() => setShowAddRuleModal(false)} className="text-slate-400 hover:text-white text-xs">
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-slate-300 font-semibold mb-1 block">Rule Title / Name:</label>
                <Input
                  type="text"
                  placeholder="e.g., Minimum Motor Capacity Requirement"
                  value={newRuleName}
                  onChange={(e) => setNewRuleName(e.target.value)}
                  className="text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-300 font-semibold mb-1 block">Category:</label>
                  <Input
                    type="text"
                    placeholder="e.g., Electrical / Safety"
                    value={newRuleCategory}
                    onChange={(e) => setNewRuleCategory(e.target.value)}
                    className="text-xs"
                  />
                </div>

                <div>
                  <label className="text-slate-300 font-semibold mb-1 block">Severity Level:</label>
                  <select
                    value={newRuleSeverity}
                    onChange={(e) => setNewRuleSeverity(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-xs text-white"
                  >
                    <option value="high">Critical / High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low / Advisory</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="text-slate-300 font-semibold mb-1 block">Requirement Text / Rule Spec:</label>
                <textarea
                  rows={4}
                  placeholder="Enter exact compliance rule or policy condition (e.g., 'The equipment motor capacity must be at least 75 kW according to electrical specifications.')..."
                  value={newRuleText}
                  onChange={(e) => setNewRuleText(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
              <Button variant="ghost" size="sm" onClick={() => setShowAddRuleModal(false)} className="text-xs">
                Cancel
              </Button>
              <Button
                variant="gradient"
                size="sm"
                disabled={isSubmittingRule}
                onClick={handleAddRuleSubmit}
                className="text-xs font-bold bg-emerald-600 hover:bg-emerald-500"
              >
                {isSubmittingRule ? <Loader2 className="w-3.5 h-3.5 animate-spin mr-1" /> : <Plus className="w-3.5 h-3.5 mr-1" />}
                Add Rule to Checklist
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Interactive PDF Viewer Modal */}
      <PdfViewerModal
        isOpen={pdfViewerState.isOpen}
        onClose={() => setPdfViewerState({ isOpen: false })}
        documentName={pdfViewerState.documentName}
        docId={pdfViewerState.docId}
        pdfBlobUrl={pdfViewerState.pdfBlobUrl}
        initialPage={pdfViewerState.initialPage}
      />
    </div>
  );
}
