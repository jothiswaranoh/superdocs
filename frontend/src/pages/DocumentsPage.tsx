import * as React from 'react';
import { useState } from 'react';
import {
  FileText,
  Search,
  Download,
  Trash2,
  Eye,
  RefreshCw,
  Layers,
  Sparkles,
  Loader2,
  Folder,
  Grid,
  CheckCircle2,
  AlertTriangle,
  Award,
  Database,
  FileSpreadsheet,
  CheckSquare,
  Square,
  Zap,
  ListTodo,
  ShieldCheck,
  Bot,
  BrainCircuit,
  Crown,
  Filter,
  User,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Modal } from '../components/ui/modal';
import { useToast } from '../components/ui/toast';
import { useDocuments } from '../hooks/useDocuments';
import { useAnalyze } from '../hooks/useAnalyze';
import { useAuth } from '../context/AuthContext';
import { apiService } from '../services/api';
import { DocumentItem, AnalyzeResponse } from '../types';
import { formatBytes } from '../components/ui/utils';
import { PdfViewerModal } from '../components/ui/PdfViewerModal';

export function DocumentsPage() {
  const { toast, showModal } = useToast();
  const { isAdmin, user: currentUser } = useAuth();
  const { data: docsResponse, isLoading, refetch } = useDocuments();
  const analyzeMutation = useAnalyze();

  const [searchTerm, setSearchTerm] = useState('');
  const [adminUserFilter, setAdminUserFilter] = useState<string>('all');
  const [selectedTag, setSelectedTag] = useState<string | null>(null);
  const [selectedDoc, setSelectedDoc] = useState<DocumentItem | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'category' | 'grid'>('category');
  const [syncBanner, setSyncBanner] = useState<{ message: string; type: 'success' | 'error' } | null>(null);

  // Multi-selection state
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [activeCardLoadingId, setActiveCardLoadingId] = useState<string | null>(null);
  const [activeCardTaskLoadingId, setActiveCardTaskLoadingId] = useState<string | null>(null);
  const [activeCardProcessLoadingId, setActiveCardProcessLoadingId] = useState<string | null>(null);
  const [isProcessingAll, setIsProcessingAll] = useState(false);

  // PDF Viewer Modal State
  const [pdfViewerState, setPdfViewerState] = useState<{
    isOpen: boolean;
    documentName?: string;
    docId?: string;
    initialPage?: number;
  }>({ isOpen: false });

  const handleOpenPdf = (documentName?: string, pageNumber?: number, docId?: string) => {
    setPdfViewerState({
      isOpen: true,
      documentName: documentName || 'Document.pdf',
      docId,
      initialPage: pageNumber || 1,
    });
  };

  const documents = docsResponse?.data || [];

  // Category Icon & Color Configuration
  const getCategoryConfig = (category: string) => {
    switch (category) {
      case 'Meetings':
        return { icon: '📁', badgeVariant: 'warning' as const, border: 'border-amber-500/30' };
      case 'Architecture':
        return { icon: '🏛️', badgeVariant: 'purple' as const, border: 'border-purple-500/30' };
      case 'Business':
        return { icon: '💼', badgeVariant: 'default' as const, border: 'border-indigo-500/30' };
      case 'Engineering':
        return { icon: '⚙️', badgeVariant: 'success' as const, border: 'border-emerald-500/30' };
      case 'Product':
        return { icon: '📦', badgeVariant: 'purple' as const, border: 'border-pink-500/30' };
      case 'Research':
        return { icon: '🔬', badgeVariant: 'default' as const, border: 'border-cyan-500/30' };
      case 'Finance':
        return { icon: '💰', badgeVariant: 'success' as const, border: 'border-teal-500/30' };
      case 'Testing':
        return { icon: '🧪', badgeVariant: 'warning' as const, border: 'border-orange-500/30' };
      case 'Documentation':
        return { icon: '📚', badgeVariant: 'secondary' as const, border: 'border-slate-600' };
      default:
        return { icon: '📄', badgeVariant: 'secondary' as const, border: 'border-slate-700' };
    }
  };

  // Filter documents
  const filteredDocs = documents.filter((doc) => {
    const matchesAdminUser =
      !isAdmin || adminUserFilter === 'all' || doc.user_id === adminUserFilter || doc.uploaded_by === adminUserFilter;
    const matchesSearch =
      doc.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (doc.summary && doc.summary.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (doc.category && doc.category.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (doc.uploaded_by && doc.uploaded_by.toLowerCase().includes(searchTerm.toLowerCase()));
    const matchesTag = !selectedTag || doc.tags.includes(selectedTag);
    return matchesAdminUser && matchesSearch && matchesTag;
  });

  // Group documents by Category
  const groupedByCategory = filteredDocs.reduce((acc, doc) => {
    const cat = doc.category || 'Uncategorized';
    if (!acc[cat]) acc[cat] = [];
    acc[cat].push(doc);
    return acc;
  }, {} as Record<string, DocumentItem[]>);

  // Unique document owners for Admin Filter
  const uniqueOwners = Array.from(new Set(documents.map((d) => d.uploaded_by || d.user_id || 'Unknown')));

  const toggleSelectDoc = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]
    );
  };

  const selectAll = () => {
    setSelectedDocIds(filteredDocs.map((d) => d.id));
  };

  const deselectAll = () => {
    setSelectedDocIds([]);
  };

  const handleProcessAll = async () => {
    setIsProcessingAll(true);
    setSyncBanner(null);
    let successCount = 0;
    let failCount = 0;

    try {
      const docsToProcess = filteredDocs.length > 0 ? filteredDocs : documents;
      for (const doc of docsToProcess) {
        try {
          await apiService.processDocument(doc.id);
          successCount++;
        } catch (err) {
          console.error(`Error processing ${doc.id}:`, err);
          failCount++;
        }
      }

      setSyncBanner({
        message: `Batch Processing Complete! Processed ${successCount} document(s) into vectorized chunks` + (failCount > 0 ? `, ${failCount} failed.` : '.'),
        type: successCount > 0 ? 'success' : 'error',
      });
      await refetch();
    } catch (err: any) {
      setSyncBanner({
        message: 'Batch processing failed: ' + (err.message || err),
        type: 'error',
      });
    } finally {
      setIsProcessingAll(false);
    }
  };

  const handleAnalyze = async () => {
    setSyncBanner(null);
    try {
      // 1. Process any unprocessed documents into chunks
      for (const doc of documents) {
        if (!doc.chunk_count || doc.chunk_count === 0) {
          try {
            await apiService.processDocument(doc.id);
          } catch (e) {
            console.warn(`Auto-process doc ${doc.id} warning:`, e);
          }
        }
      }

      // 2. Run classification analysis
      const res: AnalyzeResponse = await analyzeMutation.mutateAsync();
      setViewMode('category');

      if (res.total_failed && res.total_failed > 0) {
        setSyncBanner({
          message: `Analyzed and categorized ${res.total_analyzed} documents (${res.total_synced} saved to SuperDocs).`,
          type: 'error',
        });
      } else {
        setSyncBanner({
          message: `Successfully analyzed, chunked, and categorized ${res.total_synced || res.total_analyzed} documents into SuperDocs!`,
          type: 'success',
        });
      }
      refetch();
    } catch (err: any) {
      setSyncBanner({
        message: 'Analysis failed: ' + (err.message || err),
        type: 'error',
      });
    }
  };

  // Single-Document Summarization Action
  const handleSingleDocSummarize = async (docId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setActiveCardLoadingId(docId);
    setSyncBanner(null);

    try {
      const res = await apiService.summarizeSingleDocument(docId);
      setSyncBanner({
        message: `Successfully generated AI summary for document '${res.doc_id}' and saved to SuperDocs.`,
        type: 'success',
      });
      await refetch();
    } catch (err: any) {
      setSyncBanner({
        message: 'Document summarization failed: ' + (err.message || err),
        type: 'error',
      });
    } finally {
      setActiveCardLoadingId(null);
    }
  };

  // Single-Document Action Items Extraction Action
  const handleSingleDocTaskExtract = async (docId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setActiveCardTaskLoadingId(docId);
    setSyncBanner(null);

    try {
      const res = await apiService.extractSingleDocumentActionItems(docId);
      setSyncBanner({
        message: `Successfully extracted ${res.action_items.length} action items for document '${res.doc_id}'.`,
        type: 'success',
      });
      await refetch();
    } catch (err: any) {
      setSyncBanner({
        message: 'Action items extraction failed: ' + (err.message || err),
        type: 'error',
      });
    } finally {
      setActiveCardTaskLoadingId(null);
    }
  };

  const handleSingleDocProcess = async (docId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setActiveCardProcessLoadingId(docId);
    setSyncBanner(null);

    try {
      const res = await apiService.processDocument(docId);
      setSyncBanner({
        message: `Successfully processed document. Pages: ${res.page_count}, Chunks: ${res.chunk_count}`,
        type: 'success',
      });
      await refetch();
    } catch (err: any) {
      setSyncBanner({
        message: 'Document processing failed: ' + (err.response?.data?.detail || err.message || err),
        type: 'error',
      });
    } finally {
      setActiveCardProcessLoadingId(null);
    }
  };

  const handleDelete = async (docId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    showModal({
      title: 'Delete Document',
      description: 'Are you sure you want to delete this document from SuperDocs? This operation cannot be undone.',
      type: 'warning',
      confirmText: 'Delete',
      onConfirm: async () => {
        setDeletingId(docId);
        try {
          await apiService.deleteDocument(docId);
          if (selectedDoc?.id === docId) setSelectedDoc(null);
          setSelectedDocIds((prev) => prev.filter((i) => i !== docId));
          await refetch();
          toast('Document Deleted', 'Document removed from SuperDocs.', 'success');
        } catch (err: any) {
          toast('Failed to Delete Document', err.response?.data?.detail || err.message || String(err), 'error');
        } finally {
          setDeletingId(null);
        }
      },
    });
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white font-heading">
              {isAdmin ? `All Documents (${documents.length})` : `My Documents (${documents.length})`}
            </h1>
            <Badge variant="purple" className="flex items-center gap-1 text-[11px]">
              <Database className="w-3 h-3 text-purple-300" /> Multi-User Isolation Active
            </Badge>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            {isAdmin
              ? 'Admin Document Dashboard: Filter files across users or manage individual owner access.'
              : `Logged in as ${currentUser?.email}. Showing strictly your isolated files.`}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Button
            variant="gradient"
            size="md"
            onClick={handleProcessAll}
            disabled={isProcessingAll || documents.length === 0}
            className="bg-gradient-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500 text-white font-bold shadow-lg shadow-amber-500/20"
          >
            {isProcessingAll ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin mr-1.5" /> Processing All...
              </>
            ) : (
              <>
                <Zap className="w-4 h-4 text-amber-200 mr-1.5" /> Process All
              </>
            )}
          </Button>

          <Button
            variant="gradient"
            size="md"
            onClick={handleAnalyze}
            disabled={analyzeMutation.isPending || documents.length === 0}
            className="shadow-lg shadow-indigo-500/20"
          >
            {analyzeMutation.isPending ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin mr-1" /> Categorizing...
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-purple-200 mr-1" /> Analyze Documents
              </>
            )}
          </Button>

          <Button variant="outline" size="sm" onClick={() => refetch()}>
            <RefreshCw className="w-4 h-4 text-indigo-400" /> Refresh
          </Button>
        </div>
      </div>

      {/* Sync Status Notification Banner */}
      {syncBanner && (
        <div
          className={`p-4 rounded-xl border flex items-center justify-between animate-in fade-in duration-300 ${
            syncBanner.type === 'success'
              ? 'bg-emerald-950/40 border-emerald-500/40 text-emerald-300'
              : 'bg-rose-950/40 border-rose-500/40 text-rose-300'
          }`}
        >
          <div className="flex items-center gap-3">
            {syncBanner.type === 'success' ? (
              <CheckCircle2 className="w-5 h-5 text-emerald-400 flex-shrink-0" />
            ) : (
              <AlertTriangle className="w-5 h-5 text-rose-400 flex-shrink-0" />
            )}
            <span className="text-sm font-medium">{syncBanner.message}</span>
          </div>
          <Button variant="ghost" size="sm" onClick={() => setSyncBanner(null)} className="text-xs">
            Dismiss
          </Button>
        </div>
      )}

      {/* Controls Bar: Search, Admin Filter, Multi-selection & View Mode */}
      <Card className="glass-panel">
        <CardContent className="pt-6 flex flex-col md:flex-row gap-4 justify-between items-stretch md:items-center">
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 flex-1">
            <div className="relative flex-1">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <Input
                type="text"
                placeholder="Search documents by title, summary, or category..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-9"
              />
            </div>

            {/* Admin User Filter Dropdown */}
            {isAdmin && uniqueOwners.length > 0 && (
              <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
                <Filter className="w-3.5 h-3.5 text-amber-400" />
                <span className="text-slate-400 font-semibold">User:</span>
                <select
                  value={adminUserFilter}
                  onChange={(e) => setAdminUserFilter(e.target.value)}
                  className="bg-transparent text-slate-200 font-medium focus:outline-none cursor-pointer"
                >
                  <option value="all" className="bg-slate-950">All Users ({documents.length})</option>
                  {uniqueOwners.map((owner) => {
                    const ownerCount = documents.filter((d) => (d.uploaded_by || d.user_id) === owner).length;
                    return (
                      <option key={owner} value={owner} className="bg-slate-950">
                        {owner} ({ownerCount})
                      </option>
                    );
                  })}
                </select>
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
              {selectedDocIds.length === filteredDocs.length && filteredDocs.length > 0 ? (
                <button onClick={deselectAll} className="flex items-center gap-1.5 text-indigo-400 font-medium">
                  <CheckSquare className="w-4 h-4 text-indigo-400" /> Deselect All
                </button>
              ) : (
                <button onClick={selectAll} className="flex items-center gap-1.5 text-slate-300 hover:text-white font-medium">
                  <Square className="w-4 h-4 text-slate-500" /> Select All ({filteredDocs.length})
                </button>
              )}

              {selectedDocIds.length > 0 && (
                <Badge variant="purple" className="py-0 px-2 text-[10px]">
                  {selectedDocIds.length} Selected
                </Badge>
              )}
            </div>

            <div className="flex items-center p-1 bg-slate-900 border border-slate-800 rounded-lg">
              <button
                onClick={() => setViewMode('category')}
                className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1.5 transition-all ${
                  viewMode === 'category'
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <Folder className="w-3.5 h-3.5" /> Grouped by Category
              </button>
              <button
                onClick={() => setViewMode('grid')}
                className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1.5 transition-all ${
                  viewMode === 'grid'
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <Grid className="w-3.5 h-3.5" /> Grid View
              </button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Main Content Stream */}
      {isLoading ? (
        <div className="p-12 text-center text-slate-400 flex items-center justify-center gap-2">
          <Loader2 className="w-5 h-5 animate-spin text-indigo-400" />
          <span>Loading isolated documents from SuperDocs...</span>
        </div>
      ) : filteredDocs.length === 0 ? (
        <Card className="glass-panel p-12 text-center">
          <Layers className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-300 font-medium">No documents found matching your filter criteria</p>
        </Card>
      ) : viewMode === 'category' ? (
        /* CATEGORY GROUPED VIEW */
        <div className="space-y-8">
          {Object.entries(groupedByCategory).map(([category, catDocs]) => {
            const config = getCategoryConfig(category);
            return (
              <div key={category} className="space-y-4">
                <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                  <div className="flex items-center gap-2.5">
                    <span className="text-xl">{config.icon}</span>
                    <h2 className="text-lg font-bold text-white font-heading">{category}</h2>
                    <Badge variant={config.badgeVariant} className="ml-1 text-xs">
                      {catDocs.length} {catDocs.length === 1 ? 'file' : 'files'}
                    </Badge>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {catDocs.map((doc) => {
                    const confidencePercent = Math.round((doc.confidence || 0.95) * 100);
                    const isSelected = selectedDocIds.includes(doc.id);
                    const isCardSummarizing = activeCardLoadingId === doc.id;
                    const isCardTaskExtracting = activeCardTaskLoadingId === doc.id;
                    const isCardProcessing = activeCardProcessLoadingId === doc.id;
                    const hasActionItems = doc.action_items && doc.action_items.length > 0;

                    return (
                      <Card
                        key={doc.id}
                        onClick={() => setSelectedDoc(doc)}
                        className={`glass-card border-l-4 ${config.border} flex flex-col justify-between group cursor-pointer relative ${
                          isSelected ? 'ring-2 ring-indigo-500 bg-indigo-950/30' : ''
                        }`}
                      >
                        <div className="space-y-3">
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex items-center gap-2 min-w-0">
                              <button
                                onClick={(e) => toggleSelectDoc(doc.id, e)}
                                className="text-slate-400 hover:text-white transition-colors"
                              >
                                {isSelected ? (
                                  <CheckSquare className="w-4 h-4 text-indigo-400 flex-shrink-0" />
                                ) : (
                                  <Square className="w-4 h-4 text-slate-600 flex-shrink-0" />
                                )}
                              </button>
                              <h3 className="text-sm font-bold text-white line-clamp-1 group-hover:text-indigo-300 transition-colors">
                                {doc.title}
                              </h3>
                            </div>

                            <Button
                              variant="ghost"
                              size="icon"
                              className="w-6 h-6 text-slate-500 hover:text-rose-400"
                              onClick={(e) => handleDelete(doc.id, e)}
                              disabled={deletingId === doc.id}
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </Button>
                          </div>

                          {/* Owner Badge for Admin */}
                          {isAdmin && doc.uploaded_by && (
                            <div className="flex items-center gap-1 text-[11px] text-amber-300 font-mono">
                              <User className="w-3 h-3 text-amber-400" />
                              <span>Owner: {doc.uploaded_by}</span>
                            </div>
                          )}

                          {/* Category & Confidence Badge */}
                          <div className="space-y-1 text-xs bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/80">
                            <div className="flex items-center justify-between">
                              <span className="text-slate-400">Category:</span>
                              <span className="font-semibold text-indigo-300">{doc.category || category}</span>
                            </div>
                            <div className="flex items-center justify-between">
                              <span className="text-slate-400">Confidence:</span>
                              <span className="font-bold text-emerald-400 font-mono">{confidencePercent}%</span>
                            </div>
                            <div className="flex items-center justify-between border-t border-slate-800/80 pt-1 mt-1">
                              <span className="text-slate-400">Status:</span>
                              <span className="font-semibold text-slate-300">
                                {doc.status}
                                {doc.page_count !== undefined && ` • ${doc.page_count} Pgs`}
                                {doc.chunk_count !== undefined && ` • ${doc.chunk_count} Chks`}
                              </span>
                            </div>
                          </div>

                          {/* Document-Specific Summary */}
                          <div>
                            <span className="text-[10px] uppercase font-bold text-purple-300 tracking-wider flex items-center gap-1 mb-1">
                              <Sparkles className="w-3 h-3 text-purple-400" /> Document Summary
                            </span>
                            <p className="text-xs text-slate-300 bg-slate-950/40 p-3 rounded-lg border border-slate-800/80 leading-relaxed font-sans line-clamp-3">
                              {doc.summary || 'No summary generated yet.'}
                            </p>
                          </div>

                          {/* Document-Specific Action Items */}
                          <div className="space-y-1.5">
                            <span className="text-[10px] uppercase font-bold text-emerald-300 tracking-wider flex items-center gap-1">
                              <ListTodo className="w-3 h-3 text-emerald-400" /> Action Items
                            </span>
                            {hasActionItems ? (
                              <ul className="space-y-1 bg-slate-950/40 p-2.5 rounded-lg border border-slate-800/80 text-xs">
                                {doc.action_items!.slice(0, 2).map((item, idx) => (
                                  <li key={idx} className="flex items-start gap-1.5 text-slate-200">
                                    <span className="text-emerald-400 font-bold">•</span>
                                    <span className="line-clamp-1">
                                      {item.owner ? <strong className="text-indigo-300">{item.owner} — </strong> : null}
                                      {item.task}
                                    </span>
                                  </li>
                                ))}
                                {doc.action_items!.length > 2 && (
                                  <p className="text-[10px] text-slate-500 pl-3">
                                    +{doc.action_items!.length - 2} more task(s)...
                                  </p>
                                )}
                              </ul>
                            ) : (
                              <p className="text-xs text-slate-500 italic bg-slate-950/30 p-2 rounded border border-slate-800/60">
                                No action items found.
                              </p>
                            )}
                          </div>
                        </div>

                        {/* Card Footer Actions */}
                        <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
                          <span className="text-slate-500 font-mono">{formatBytes(doc.size_bytes)}</span>

                          <div className="flex items-center gap-1">
                            <Button
                              variant="outline"
                              size="sm"
                              className="h-7 px-2 text-[11px] border-blue-500/40 text-blue-300 hover:bg-blue-950/60"
                              onClick={(e) => handleSingleDocProcess(doc.id, e)}
                              disabled={isCardProcessing}
                            >
                              {isCardProcessing ? (
                                <Loader2 className="w-3 h-3 animate-spin text-blue-400" />
                              ) : (
                                <>
                                  <RefreshCw className="w-3 h-3 text-blue-400 mr-1" /> Process
                                </>
                              )}
                            </Button>

                            <Button
                              variant="outline"
                              size="sm"
                              className="h-7 px-2 text-[11px] border-emerald-500/40 text-emerald-300 hover:bg-emerald-950/60"
                              onClick={(e) => handleSingleDocTaskExtract(doc.id, e)}
                              disabled={isCardTaskExtracting}
                            >
                              {isCardTaskExtracting ? (
                                <Loader2 className="w-3 h-3 animate-spin text-emerald-400" />
                              ) : (
                                <>
                                  <ListTodo className="w-3 h-3 text-emerald-400 mr-1" /> Tasks
                                </>
                              )}
                            </Button>

                            <Button
                              variant="outline"
                              size="sm"
                              className="h-7 px-2 text-[11px] border-purple-500/40 text-purple-300 hover:bg-purple-950/60"
                              onClick={(e) => handleSingleDocSummarize(doc.id, e)}
                              disabled={isCardSummarizing}
                            >
                              {isCardSummarizing ? (
                                <Loader2 className="w-3 h-3 animate-spin text-purple-400" />
                              ) : (
                                <>
                                  <Sparkles className="w-3 h-3 text-purple-400 mr-1" /> Summary
                                </>
                              )}
                            </Button>

                            <a
                              href={apiService.getDownloadUrl(doc.id)}
                              target="_blank"
                              rel="noreferrer"
                              download
                              onClick={(e) => e.stopPropagation()}
                            >
                              <Button variant="ghost" size="sm" className="h-7 px-2 text-indigo-400">
                                <Download className="w-3.5 h-3.5" />
                              </Button>
                            </a>
                          </div>
                        </div>
                      </Card>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        /* FLAT GRID VIEW */
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredDocs.map((doc) => {
            const confidencePercent = Math.round((doc.confidence || 0.95) * 100);
            const config = getCategoryConfig(doc.category || 'Other');
            const isSelected = selectedDocIds.includes(doc.id);
            const isCardSummarizing = activeCardLoadingId === doc.id;
            const isCardTaskExtracting = activeCardTaskLoadingId === doc.id;
            const isCardProcessing = activeCardProcessLoadingId === doc.id;

            return (
              <Card
                key={doc.id}
                onClick={() => setSelectedDoc(doc)}
                className={`glass-card flex flex-col justify-between group cursor-pointer ${
                  isSelected ? 'ring-2 ring-indigo-500 bg-indigo-950/30' : ''
                }`}
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <button
                        onClick={(e) => toggleSelectDoc(doc.id, e)}
                        className="text-slate-400 hover:text-white"
                      >
                        {isSelected ? (
                          <CheckSquare className="w-4 h-4 text-indigo-400" />
                        ) : (
                          <Square className="w-4 h-4 text-slate-600" />
                        )}
                      </button>
                      <div className="p-2 rounded-xl bg-slate-800/80 border border-slate-700 text-indigo-400">
                        <FileText className="w-4 h-4" />
                      </div>
                    </div>
                    <div className="text-right">
                      <Badge variant={config.badgeVariant}>
                        {doc.category || 'Uncategorized'}
                      </Badge>
                      <p className="text-[11px] font-mono text-emerald-400 mt-0.5">Confidence: {confidencePercent}%</p>
                    </div>
                  </div>

                  <h3 className="text-sm font-semibold text-white line-clamp-1 group-hover:text-indigo-300 transition-colors">
                    {doc.title}
                  </h3>

                  {isAdmin && doc.uploaded_by && (
                    <p className="text-[11px] text-amber-300 font-mono">Owner: {doc.uploaded_by}</p>
                  )}

                  <div className="flex items-center gap-2 text-[10px] text-slate-400 font-mono">
                    <span>Status: {doc.status}</span>
                    {doc.page_count !== undefined && <span>• Pgs: {doc.page_count}</span>}
                    {doc.chunk_count !== undefined && <span>• Chunks: {doc.chunk_count}</span>}
                  </div>

                  <div className="bg-slate-950/40 p-3 rounded-lg border border-slate-800/80">
                    <span className="text-[10px] uppercase font-bold text-purple-300 tracking-wider flex items-center gap-1 mb-1">
                      <Sparkles className="w-3 h-3 text-purple-400" /> Document Summary
                    </span>
                    <p className="text-xs text-slate-300 leading-relaxed line-clamp-3">
                      {doc.summary || 'No summary generated.'}
                    </p>
                  </div>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
                  <span className="text-slate-500 font-mono">{formatBytes(doc.size_bytes)}</span>
                  <div className="flex items-center gap-1">
                    <Button
                      variant="outline"
                      size="sm"
                      className="h-7 px-2 text-[11px] border-blue-500/40 text-blue-300 hover:bg-blue-950/60"
                      onClick={(e) => handleSingleDocProcess(doc.id, e)}
                      disabled={isCardProcessing}
                    >
                      {isCardProcessing ? (
                        <Loader2 className="w-3 h-3 animate-spin text-blue-400" />
                      ) : (
                        <>
                          <RefreshCw className="w-3 h-3 text-blue-400 mr-1" /> Process
                        </>
                      )}
                    </Button>

                    <Button
                      variant="outline"
                      size="sm"
                      className="h-7 px-2 text-[11px] border-emerald-500/40 text-emerald-300 hover:bg-emerald-950/60"
                      onClick={(e) => handleSingleDocTaskExtract(doc.id, e)}
                      disabled={isCardTaskExtracting}
                    >
                      {isCardTaskExtracting ? (
                        <Loader2 className="w-3 h-3 animate-spin text-emerald-400" />
                      ) : (
                        <>
                          <ListTodo className="w-3 h-3 text-emerald-400 mr-1" /> Tasks
                        </>
                      )}
                    </Button>

                    <Button
                      variant="outline"
                      size="sm"
                      className="h-7 px-2 text-[11px] border-purple-500/40 text-purple-300 hover:bg-purple-950/60"
                      onClick={(e) => handleSingleDocSummarize(doc.id, e)}
                      disabled={isCardSummarizing}
                    >
                      {isCardSummarizing ? (
                        <Loader2 className="w-3 h-3 animate-spin text-purple-400" />
                      ) : (
                        <>
                          <Sparkles className="w-3 h-3 text-purple-400 mr-1" /> Summary
                        </>
                      )}
                    </Button>

                    <a
                      href={apiService.getDownloadUrl(doc.id)}
                      target="_blank"
                      rel="noreferrer"
                      download
                      onClick={(e) => e.stopPropagation()}
                    >
                      <Button variant="ghost" size="sm" className="h-8 px-2 text-indigo-400">
                        <Download className="w-3.5 h-3.5" />
                      </Button>
                    </a>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Single Document Inspector Modal */}
      <Modal
        isOpen={!!selectedDoc}
        onClose={() => setSelectedDoc(null)}
        title="Document Analysis Inspector"
        className="max-w-xl"
      >
        {selectedDoc && (
          <div className="space-y-4 text-sm text-slate-300">
            <div>
              <span className="text-xs text-slate-500 uppercase font-bold tracking-wider">Document Title</span>
              <p className="font-semibold text-white text-base mt-0.5">{selectedDoc.title}</p>
            </div>

            <div className="grid grid-cols-2 gap-4 bg-slate-950/60 p-3 rounded-lg border border-slate-800">
              <div>
                <span className="text-xs text-slate-500">SuperDocs ID:</span>
                <p className="font-mono text-xs text-purple-300 font-bold">
                  {selectedDoc.superdocs_id || `sd-${selectedDoc.id}`}
                </p>
              </div>
              <div>
                <span className="text-xs text-slate-500">Category:</span>
                <p className="font-bold text-indigo-300 flex items-center gap-1">
                  {getCategoryConfig(selectedDoc.category || 'Other').icon} {selectedDoc.category || 'Uncategorized'}
                </p>
              </div>
              <div>
                <span className="text-xs text-slate-500">Document Owner:</span>
                <p className="font-semibold text-amber-300 font-mono text-xs">
                  {selectedDoc.uploaded_by || selectedDoc.user_id || 'System'}
                </p>
              </div>
              <div>
                <span className="text-xs text-slate-500">Format & Size:</span>
                <p className="font-medium text-slate-200">{selectedDoc.file_type} • {formatBytes(selectedDoc.size_bytes)}</p>
              </div>
              <div>
                <span className="text-xs text-slate-500">Processing Status:</span>
                <div className="flex items-center gap-2 mt-0.5">
                  <Badge variant={selectedDoc.status === 'indexed' ? 'success' : selectedDoc.status === 'processing' ? 'warning' : 'secondary'}>
                    {selectedDoc.status}
                  </Badge>
                  {selectedDoc.page_count !== undefined && (
                    <span className="text-xs text-slate-400">{selectedDoc.page_count} Pages</span>
                  )}
                  {selectedDoc.chunk_count !== undefined && (
                    <span className="text-xs text-slate-400">• {selectedDoc.chunk_count} Chunks</span>
                  )}
                </div>
              </div>
            </div>

            {/* Document Specific Summary */}
            <div>
              <span className="text-xs text-slate-500 uppercase font-bold tracking-wider flex items-center gap-1 mb-1">
                <Sparkles className="w-3.5 h-3.5 text-purple-400" /> Document Summary
              </span>
              <p className="bg-slate-950/70 p-3.5 rounded-xl border border-slate-800 leading-relaxed text-xs text-slate-200 font-sans whitespace-pre-wrap">
                {selectedDoc.summary || 'No summary generated yet.'}
              </p>
            </div>

            {/* Document Specific Action Items */}
            <div>
              <span className="text-xs text-slate-500 uppercase font-bold tracking-wider flex items-center gap-1 mb-1.5">
                <ListTodo className="w-3.5 h-3.5 text-emerald-400" /> Action Items
              </span>
              {selectedDoc.action_items && selectedDoc.action_items.length > 0 ? (
                <div className="space-y-2 bg-slate-950/70 p-3 rounded-xl border border-slate-800 text-xs">
                  {selectedDoc.action_items.map((item, idx) => (
                    <div key={idx} className="flex items-start justify-between p-2 rounded bg-slate-900/80 border border-slate-800">
                      <div className="flex items-start gap-2">
                        <span className="text-emerald-400 font-bold">•</span>
                        <div>
                          <p className="text-xs font-medium text-slate-200">{item.task}</p>
                          {item.owner && (
                            <span className="text-[11px] text-indigo-300">Assignee: {item.owner}</span>
                          )}
                        </div>
                      </div>
                      {item.due_date && (
                        <Badge variant="warning" className="text-[10px] py-0 font-mono">
                          Due: {item.due_date}
                        </Badge>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500 italic bg-slate-950/40 p-3 rounded-lg border border-slate-800/80">
                  No action items found.
                </p>
              )}
            </div>

            <div className="flex justify-between items-center pt-2">
              <Button
                variant="destructive"
                size="sm"
                onClick={(e) => handleDelete(selectedDoc.id, e)}
              >
                <Trash2 className="w-3.5 h-3.5" /> Delete Document
              </Button>

              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={() => setSelectedDoc(null)}>
                  Close
                </Button>
                
                <Button 
                  variant="outline" 
                  size="sm" 
                  className="border-blue-500/40 text-blue-300 hover:bg-blue-950/60"
                  onClick={(e) => {
                    handleSingleDocProcess(selectedDoc.id, e);
                    // Close modal or keep it open; keeping it open will just show loading in background
                  }}
                  disabled={activeCardProcessLoadingId === selectedDoc.id}
                >
                  {activeCardProcessLoadingId === selectedDoc.id ? (
                    <Loader2 className="w-4 h-4 animate-spin text-blue-400" />
                  ) : (
                    <>
                      <RefreshCw className="w-4 h-4 mr-1" /> Process
                    </>
                  )}
                </Button>

                <a
                  href={apiService.getDownloadUrl(selectedDoc.id)}
                  target="_blank"
                  rel="noreferrer"
                  download
                >
                  <Button variant="gradient" size="sm">
                    <Download className="w-4 h-4" /> Download File
                  </Button>
                </a>
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Interactive PDF Viewer Modal */}
      <PdfViewerModal
        isOpen={pdfViewerState.isOpen}
        onClose={() => setPdfViewerState({ isOpen: false })}
        documentName={pdfViewerState.documentName}
        docId={pdfViewerState.docId}
        initialPage={pdfViewerState.initialPage}
      />
    </div>
  );
}
