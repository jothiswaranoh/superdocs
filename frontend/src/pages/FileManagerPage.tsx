import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FolderKanban,
  FileText,
  Search,
  Download,
  Trash2,
  Eye,
  RefreshCw,
  Zap,
  Sparkles,
  Loader2,
  Folder,
  Grid,
  List,
  UploadCloud,
  CheckCircle2,
  AlertTriangle,
  Database,
  FileSpreadsheet,
  Layers,
  Filter,
  Bot,
  FileCheck,
  ClipboardList,
  BarChart3,
  HardDrive,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { useToast } from '../components/ui/toast';
import { useDocuments } from '../hooks/useDocuments';
import { useAnalyze } from '../hooks/useAnalyze';
import { useAuth } from '../context/AuthContext';
import { apiService } from '../services/api';
import { DocumentItem } from '../types';
import { formatBytes } from '../components/ui/utils';
import { PdfViewerModal } from '../components/ui/PdfViewerModal';

export function FileManagerPage() {
  const navigate = useNavigate();
  const { toast, showModal } = useToast();
  const { isAdmin, user: currentUser } = useAuth();
  const { data: docsResponse, isLoading, refetch } = useDocuments();
  const analyzeMutation = useAnalyze();

  const [searchTerm, setSearchTerm] = useState('');
  const [activeTab, setActiveTab] = useState<'all' | 'pdf' | 'fat' | 'reports' | 'text'>('all');
  const [viewMode, setViewMode] = useState<'table' | 'grid'>('table');
  const [syncBanner, setSyncBanner] = useState<{ message: string; type: 'success' | 'error' } | null>(null);

  // Loading states
  const [isProcessingAll, setIsProcessingAll] = useState(false);
  const [activeLoadingId, setActiveLoadingId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  // PDF Viewer Modal State
  const [pdfViewerState, setPdfViewerState] = useState<{
    isOpen: boolean;
    documentName?: string;
    docId?: string;
    pdfBlobUrl?: string;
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

  // Filter documents based on tab and search query
  const filteredDocs = documents.filter((doc) => {
    const titleLower = doc.title.toLowerCase();
    const matchesSearch =
      titleLower.includes(searchTerm.toLowerCase()) ||
      (doc.summary && doc.summary.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (doc.category && doc.category.toLowerCase().includes(searchTerm.toLowerCase()));

    if (!matchesSearch) return false;

    if (activeTab === 'pdf') {
      return titleLower.endsWith('.pdf') || doc.file_type?.toLowerCase() === 'pdf';
    }
    if (activeTab === 'fat') {
      return titleLower.includes('fat') || titleLower.includes('protocol') || titleLower.includes('checklist');
    }
    if (activeTab === 'reports') {
      return titleLower.includes('report') || titleLower.includes('summary') || doc.category === 'Research';
    }
    if (activeTab === 'text') {
      return titleLower.endsWith('.txt') || titleLower.endsWith('.md') || titleLower.endsWith('.docx');
    }

    return true;
  });

  // Calculate workspace stats
  const totalSizeBytes = documents.reduce((sum, d) => sum + (d.size_bytes || 0), 0);
  const pdfCount = documents.filter((d) => d.title.toLowerCase().endsWith('.pdf') || d.file_type?.toLowerCase() === 'pdf').length;
  const fatCount = documents.filter((d) => d.title.toLowerCase().includes('fat') || d.title.toLowerCase().includes('protocol')).length;
  const totalChunksCount = documents.reduce((sum, d) => sum + (d.chunk_count || 0), 0);

  // Batch Action: Process All Documents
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

  // Analyze & Categorize
  const handleAnalyzeAll = async () => {
    setSyncBanner(null);
    try {
      const res = await analyzeMutation.mutateAsync();
      setSyncBanner({
        message: `Successfully analyzed and categorized ${res.total_synced || res.total_analyzed} document(s) into SuperDocs!`,
        type: 'success',
      });
      await refetch();
    } catch (err: any) {
      setSyncBanner({
        message: 'Document analysis failed: ' + (err.message || err),
        type: 'error',
      });
    }
  };

  // Single file actions
  const handleProcessSingle = async (docId: string) => {
    setActiveLoadingId(docId);
    try {
      const res = await apiService.processDocument(docId);
      toast('Document Processed', `Pages: ${res.page_count}, Chunks: ${res.chunk_count}`, 'success');
      await refetch();
    } catch (err: any) {
      toast('Processing Failed', err.response?.data?.detail || err.message || String(err), 'error');
    } finally {
      setActiveLoadingId(null);
    }
  };

  const handleSummarizeSingle = async (docId: string) => {
    setActiveLoadingId(docId);
    try {
      await apiService.summarizeSingleDocument(docId);
      toast('AI Summary Generated', 'Summary saved to document record.', 'success');
      await refetch();
    } catch (err: any) {
      toast('Summarization Failed', err.message || String(err), 'error');
    } finally {
      setActiveLoadingId(null);
    }
  };

  const handleExtractActionItemsSingle = async (docId: string) => {
    setActiveLoadingId(docId);
    try {
      const res = await apiService.extractSingleDocumentActionItems(docId);
      toast('Action Items Extracted', `Found ${res.action_items.length} task(s).`, 'success');
      await refetch();
    } catch (err: any) {
      toast('Extraction Failed', err.message || String(err), 'error');
    } finally {
      setActiveLoadingId(null);
    }
  };

  const handleDeleteDoc = async (docId: string, title: string) => {
    showModal({
      title: `Delete '${title}'`,
      description: 'Are you sure you want to delete this document file? This action cannot be undone.',
      type: 'warning',
      confirmText: 'Delete File',
      onConfirm: async () => {
        setDeletingId(docId);
        try {
          await apiService.deleteDocument(docId);
          await refetch();
          toast('File Deleted', `'${title}' deleted from workspace.`, 'success');
        } catch (err: any) {
          toast('Delete Failed', err.message || String(err), 'error');
        } finally {
          setDeletingId(null);
        }
      },
    });
  };

  return (
    <div className="space-y-6 max-w-[1700px] mx-auto w-full">
      {/* Header & Main Action Controls */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-3 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-indigo-500/10 border border-indigo-500/30 text-indigo-400">
              <FolderKanban className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white font-heading flex items-center gap-2">
                SuperDocs File & Document Manager
              </h1>
              <p className="text-xs text-slate-400 mt-0.5">
                Centralized workspace manager for uploaded specs, generated FAT protocols, research reports, and PDF assets.
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            variant="gradient"
            size="sm"
            onClick={handleProcessAll}
            disabled={isProcessingAll || documents.length === 0}
            className="bg-gradient-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500 text-white font-bold h-9 px-3.5 text-xs shadow-md shadow-amber-500/20"
          >
            {isProcessingAll ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin mr-1.5" /> Processing All...
              </>
            ) : (
              <>
                <Zap className="w-4 h-4 text-amber-200 mr-1.5" /> Process All Files
              </>
            )}
          </Button>

          <Button
            variant="gradient"
            size="sm"
            onClick={handleAnalyzeAll}
            disabled={analyzeMutation.isPending || documents.length === 0}
            className="h-9 px-3.5 text-xs font-bold shadow-md shadow-indigo-500/20"
          >
            {analyzeMutation.isPending ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin mr-1.5" /> Categorizing...
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-purple-200 mr-1.5" /> Categorize & Analyze
              </>
            )}
          </Button>

          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate('/import')}
            className="border-indigo-500/40 text-indigo-300 hover:bg-indigo-950/40 h-9 px-3.5 text-xs font-bold"
          >
            <UploadCloud className="w-4 h-4 mr-1.5 text-indigo-400" /> Upload Files
          </Button>

          <Button variant="ghost" size="sm" onClick={() => refetch()} className="h-9 w-9 p-0 text-slate-400 hover:text-white">
            <RefreshCw className="w-4 h-4" />
          </Button>
        </div>
      </div>

      {/* Sync Status Banner */}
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
              <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
            ) : (
              <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0" />
            )}
            <span className="text-sm font-medium">{syncBanner.message}</span>
          </div>
          <Button variant="ghost" size="sm" onClick={() => setSyncBanner(null)} className="text-xs">
            Dismiss
          </Button>
        </div>
      )}

      {/* Workspace Statistics Widgets */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <Card className="bg-slate-950/80 border-slate-800 glass-panel">
          <CardContent className="p-4 flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-indigo-500/10 border border-indigo-500/30 text-indigo-400 shrink-0">
              <Folder className="w-5 h-5" />
            </div>
            <div>
              <p className="text-[11px] font-mono uppercase text-slate-400 font-bold">Total Files</p>
              <h3 className="text-lg font-bold text-white font-heading">{documents.length}</h3>
              <p className="text-[10px] text-slate-400">{formatBytes(totalSizeBytes)} total</p>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-950/80 border-slate-800 glass-panel">
          <CardContent className="p-4 flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 shrink-0">
              <FileText className="w-5 h-5" />
            </div>
            <div>
              <p className="text-[11px] font-mono uppercase text-slate-400 font-bold">PDF Documents</p>
              <h3 className="text-lg font-bold text-cyan-300 font-heading">{pdfCount}</h3>
              <p className="text-[10px] text-slate-400">PDF specifications</p>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-950/80 border-slate-800 glass-panel">
          <CardContent className="p-4 flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-purple-500/10 border border-purple-500/30 text-purple-400 shrink-0">
              <ClipboardList className="w-5 h-5" />
            </div>
            <div>
              <p className="text-[11px] font-mono uppercase text-slate-400 font-bold">FAT Protocols</p>
              <h3 className="text-lg font-bold text-purple-300 font-heading">{fatCount}</h3>
              <p className="text-[10px] text-slate-400">Generated FAT PDFs</p>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-950/80 border-slate-800 glass-panel">
          <CardContent className="p-4 flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 shrink-0">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <p className="text-[11px] font-mono uppercase text-slate-400 font-bold">Vector Chunks</p>
              <h3 className="text-lg font-bold text-emerald-300 font-heading">{totalChunksCount}</h3>
              <p className="text-[10px] text-slate-400">RAG Search Chunks</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Filter Tabs & Search Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-950/60 p-3 rounded-2xl border border-slate-800">
        {/* Category Tabs */}
        <div className="flex items-center gap-1 overflow-x-auto pb-1 sm:pb-0 font-sans text-xs">
          <button
            type="button"
            onClick={() => setActiveTab('all')}
            className={`px-3 py-1.5 rounded-lg font-bold transition-all whitespace-nowrap ${
              activeTab === 'all' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            📁 All Files ({documents.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('pdf')}
            className={`px-3 py-1.5 rounded-lg font-bold transition-all whitespace-nowrap ${
              activeTab === 'pdf' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            📄 PDF Specs ({pdfCount})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('fat')}
            className={`px-3 py-1.5 rounded-lg font-bold transition-all whitespace-nowrap ${
              activeTab === 'fat' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            📋 FAT Protocols ({fatCount})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('reports')}
            className={`px-3 py-1.5 rounded-lg font-bold transition-all whitespace-nowrap ${
              activeTab === 'reports' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            📊 Reports
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('text')}
            className={`px-3 py-1.5 rounded-lg font-bold transition-all whitespace-nowrap ${
              activeTab === 'text' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            📝 Text & Markdown
          </button>
        </div>

        {/* Search Bar & View Mode Switcher */}
        <div className="flex items-center gap-2 shrink-0">
          <div className="relative flex-1 sm:w-64">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <Input
              type="text"
              placeholder="Filter by filename, tag..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-8 h-8 text-xs bg-slate-900/80 border-slate-800"
            />
          </div>

          <div className="flex items-center bg-slate-900 border border-slate-800 p-0.5 rounded-lg">
            <button
              type="button"
              onClick={() => setViewMode('table')}
              className={`p-1.5 rounded ${viewMode === 'table' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}`}
              title="Table View"
            >
              <List className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setViewMode('grid')}
              className={`p-1.5 rounded ${viewMode === 'grid' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}`}
              title="Grid View"
            >
              <Grid className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Main Files Display */}
      {isLoading ? (
        <div className="p-12 text-center text-slate-400 space-y-3">
          <Loader2 className="w-8 h-8 animate-spin mx-auto text-indigo-400" />
          <p className="text-sm font-medium">Loading workspace files...</p>
        </div>
      ) : filteredDocs.length === 0 ? (
        <Card className="bg-slate-950/60 border-slate-800 glass-panel">
          <CardContent className="p-12 text-center space-y-3">
            <Folder className="w-12 h-12 text-slate-600 mx-auto" />
            <h3 className="text-base font-bold text-slate-200">No Files Found</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">
              No files match your current tab or search criteria. Upload new specs or generate FAT protocols to view them here.
            </p>
            <Button
              variant="gradient"
              size="sm"
              onClick={() => navigate('/import')}
              className="text-xs font-bold mt-2"
            >
              <UploadCloud className="w-4 h-4 mr-1.5" /> Import New File
            </Button>
          </CardContent>
        </Card>
      ) : viewMode === 'table' ? (
        /* Table View */
        <Card className="bg-slate-950/80 border-slate-800 glass-panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900/90 text-slate-400 font-mono text-[10px] uppercase border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Document Name</th>
                  <th className="py-3 px-4">Category</th>
                  <th className="py-3 px-4">Size</th>
                  <th className="py-3 px-4">Chunks</th>
                  <th className="py-3 px-4">Owner</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filteredDocs.map((doc) => {
                  const isPdf = doc.title.toLowerCase().endsWith('.pdf') || doc.file_type?.toLowerCase() === 'pdf';
                  const isLoadingThis = activeLoadingId === doc.id;
                  return (
                    <tr key={doc.id} className="hover:bg-slate-900/50 transition-colors">
                      <td className="py-3 px-4 font-semibold text-white">
                        <div className="flex items-center gap-2 min-w-0">
                          <FileText className={`w-4 h-4 shrink-0 ${isPdf ? 'text-rose-400' : 'text-indigo-400'}`} />
                          <span className="truncate max-w-xs">{doc.title}</span>
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <Badge variant="purple" className="text-[10px]">
                          {doc.category || 'Uncategorized'}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-400">{formatBytes(doc.size_bytes || 0)}</td>
                      <td className="py-3 px-4 font-mono text-cyan-400">{doc.chunk_count || 0} Chks</td>
                      <td className="py-3 px-4 text-slate-400 font-mono truncate max-w-[140px]">{doc.uploaded_by || doc.user_id || 'User'}</td>
                      <td className="py-3 px-4">
                        <Badge variant={doc.status === 'ready' || doc.status === 'indexed' ? 'success' : 'warning'} className="uppercase text-[9px]">
                          {doc.status || 'uploaded'}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleOpenPdf(doc.title, 1, doc.id)}
                            className="h-7 px-2 text-[11px] text-cyan-400 hover:text-cyan-300 hover:bg-cyan-950/50 font-bold border border-cyan-800/40"
                            title="Preview in PDF Viewer"
                          >
                            <Eye className="w-3.5 h-3.5 mr-1" /> View PDF
                          </Button>

                          <a
                            href={`${import.meta.env.VITE_API_BASE_URL || ''}/api/documents/stream-file?filename=${encodeURIComponent(doc.title)}`}
                            download={doc.title}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center justify-center h-7 px-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-[11px] font-semibold text-slate-300 border border-slate-800 transition-colors"
                            title="Download file"
                          >
                            <Download className="w-3.5 h-3.5 text-indigo-400" />
                          </a>

                          <Button
                            variant="ghost"
                            size="sm"
                            disabled={isLoadingThis}
                            onClick={() => handleProcessSingle(doc.id)}
                            className="h-7 px-2 text-[11px] text-amber-300 hover:bg-amber-950/40 font-semibold border border-amber-800/40"
                            title="Extract text & chunks for AI RAG"
                          >
                            {isLoadingThis ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Zap className="w-3.5 h-3.5" />}
                          </Button>

                          <Button
                            variant="ghost"
                            size="sm"
                            disabled={deletingId === doc.id}
                            onClick={() => handleDeleteDoc(doc.id, doc.title)}
                            className="h-7 w-7 p-0 text-slate-500 hover:text-rose-400 hover:bg-rose-950/40 rounded-lg"
                            title="Delete file"
                          >
                            {deletingId === doc.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Trash2 className="w-3.5 h-3.5" />}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      ) : (
        /* Grid View */
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredDocs.map((doc) => {
            const isPdf = doc.title.toLowerCase().endsWith('.pdf') || doc.file_type?.toLowerCase() === 'pdf';
            const isLoadingThis = activeLoadingId === doc.id;
            return (
              <Card key={doc.id} className="bg-slate-950/80 border-slate-800 glass-panel flex flex-col justify-between p-4 space-y-3">
                <div className="space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <div className={`p-2 rounded-lg shrink-0 ${isPdf ? 'bg-rose-500/10 text-rose-400 border border-rose-500/30' : 'bg-indigo-500/10 text-indigo-400 border border-indigo-500/30'}`}>
                        <FileText className="w-4 h-4" />
                      </div>
                      <h3 className="font-bold text-sm text-white truncate font-heading">{doc.title}</h3>
                    </div>
                    <Badge variant="purple" className="text-[9px] shrink-0">
                      {doc.category || 'Uncategorized'}
                    </Badge>
                  </div>

                  <p className="text-xs text-slate-400 line-clamp-2">{doc.summary || 'Uploaded workspace document.'}</p>

                  <div className="flex items-center justify-between text-[11px] text-slate-500 font-mono pt-2 border-t border-slate-800/80">
                    <span>{formatBytes(doc.size_bytes || 0)}</span>
                    <span className="text-cyan-400 font-semibold">{doc.chunk_count || 0} Chunks</span>
                  </div>
                </div>

                <div className="flex items-center justify-between gap-1.5 pt-2 border-t border-slate-800">
                  <Button
                    variant="gradient"
                    size="sm"
                    onClick={() => handleOpenPdf(doc.title, 1, doc.id)}
                    className="w-full text-xs font-bold h-8 bg-cyan-700 hover:bg-cyan-600"
                  >
                    <Eye className="w-3.5 h-3.5 mr-1" /> View PDF
                  </Button>

                  <Button
                    variant="outline"
                    size="sm"
                    disabled={isLoadingThis}
                    onClick={() => handleProcessSingle(doc.id)}
                    className="h-8 px-2.5 border-slate-700 text-slate-300 text-xs"
                    title="Process Document"
                  >
                    {isLoadingThis ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Zap className="w-3.5 h-3.5" />}
                  </Button>

                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDeleteDoc(doc.id, doc.title)}
                    className="h-8 w-8 p-0 text-slate-400 hover:text-rose-400 hover:bg-slate-900"
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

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
