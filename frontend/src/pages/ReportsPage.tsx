import * as React from 'react';
import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import {
  FileSpreadsheet,
  Plus,
  Download,
  Eye,
  Sparkles,
  CheckCircle2,
  FileText,
  Search,
  Filter,
  Trash2,
  Printer,
  FileCode,
  Loader2,
  RefreshCw,
  Database,
  Calendar,
  User,
  ShieldCheck,
  Bot,
  Layers,
  ArrowUpDown,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Modal } from '../components/ui/modal';
import { MarkdownRenderer } from '../components/ui/MarkdownRenderer';
import { useAuth } from '../context/AuthContext';
import { apiService } from '../services/api';
import { ReportItem, ReportListResponse } from '../types';

export function ReportsPage() {
  const { user: currentUser, isAdmin } = useAuth();
  const [searchTerm, setSearchTerm] = useState('');
  const [reportTypeFilter, setReportTypeFilter] = useState('all');
  const [adminUserFilter, setAdminUserFilter] = useState('all');
  const [sortBy, setSortBy] = useState<'newest' | 'oldest' | 'title'>('newest');
  const [selectedReport, setSelectedReport] = useState<ReportItem | null>(null);

  const { data: reportsResponse, isLoading, refetch } = useQuery<ReportListResponse>({
    queryKey: ['reportsLibrary', reportTypeFilter, adminUserFilter],
    queryFn: () => apiService.getReports(reportTypeFilter, adminUserFilter),
  });

  const deleteReportMutation = useMutation<{ success: boolean; message: string }, Error, string>({
    mutationFn: (reportId) => apiService.deleteReportItem(reportId),
    onSuccess: () => {
      if (selectedReport) setSelectedReport(null);
      refetch();
    },
  });

  const reports = reportsResponse?.data || [];

  // Get unique owners for Admin filter
  const uniqueOwners = Array.from(new Set(reports.map((r) => r.generated_by || r.user_id || 'System')));

  // Filter & Sort reports
  const filteredReports = reports.filter((rep) => {
    const matchesSearch =
      rep.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (rep.markdown_content && rep.markdown_content.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (rep.report_type && rep.report_type.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (rep.generated_by && rep.generated_by.toLowerCase().includes(searchTerm.toLowerCase()));

    const matchesType = reportTypeFilter === 'all' || rep.report_type.toLowerCase() === reportTypeFilter.toLowerCase();
    const matchesAdminUser = !isAdmin || adminUserFilter === 'all' || rep.generated_by === adminUserFilter || rep.user_id === adminUserFilter;

    return matchesSearch && matchesType && matchesAdminUser;
  });

  // Sort
  filteredReports.sort((a, b) => {
    if (sortBy === 'newest') return new Date(b.generated_at).getTime() - new Date(a.generated_at).getTime();
    if (sortBy === 'oldest') return new Date(a.generated_at).getTime() - new Date(b.generated_at).getTime();
    if (sortBy === 'title') return a.title.localeCompare(b.title);
    return 0;
  });

  const getReportTypeBadge = (type: string) => {
    switch (type) {
      case 'Project Report':
        return { variant: 'purple' as const, icon: Sparkles };
      case 'AI Agent Report':
        return { variant: 'success' as const, icon: Bot };
      case 'Executive Summary':
        return { variant: 'default' as const, icon: FileSpreadsheet };
      case 'Research Report':
        return { variant: 'purple' as const, icon: Database };
      case 'Risk Report':
        return { variant: 'danger' as const, icon: ShieldCheck };
      case 'Performance Report':
        return { variant: 'warning' as const, icon: Layers };
      default:
        return { variant: 'secondary' as const, icon: FileText };
    }
  };

  const handleDownloadMarkdown = (rep: ReportItem, e: React.MouseEvent) => {
    e.stopPropagation();
    const blob = new Blob([rep.markdown_content], { type: 'text/markdown;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `${rep.title.replace(/\s+/g, '_')}_Report.md`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleDownloadPDF = (rep: ReportItem, e: React.MouseEvent) => {
    e.stopPropagation();
    setSelectedReport(rep);
    setTimeout(() => window.print(), 300);
  };

  const handleDelete = (reportId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!window.confirm('Are you sure you want to delete this report from the Reports Library?')) return;
    deleteReportMutation.mutate(reportId);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 print:hidden">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white font-heading">
              {isAdmin ? `Reports Library (${reports.length})` : `My Reports Library (${reports.length})`}
            </h1>
            <Badge variant="purple" className="flex items-center gap-1 text-[11px]">
              <Database className="w-3 h-3 text-purple-300" /> Multi-User Report Store
            </Badge>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            {isAdmin
              ? 'Central repository for all AI-generated project briefs, AI Agent logs, research reports, and executive summaries across all users.'
              : `Showing strictly reports generated by ${currentUser?.email}. Browse, search, reopen, or download your AI reports.`}
          </p>
        </div>

        <Button variant="outline" size="sm" onClick={() => refetch()}>
          <RefreshCw className="w-4 h-4 text-indigo-400 mr-1" /> Refresh Library
        </Button>
      </div>

      {/* Controls Bar: Search, Type Filter, Sort, Admin User Filter */}
      <Card className="glass-panel print:hidden">
        <CardContent className="pt-6 flex flex-col md:flex-row gap-4 justify-between items-stretch md:items-center">
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 flex-1">
            {/* Search Bar */}
            <div className="relative flex-1">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <Input
                type="text"
                placeholder="Search reports by title, type, content, or author..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-9"
              />
            </div>

            {/* Report Type Filter Dropdown */}
            <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
              <Filter className="w-3.5 h-3.5 text-purple-400" />
              <span className="text-slate-400 font-semibold">Type:</span>
              <select
                value={reportTypeFilter}
                onChange={(e) => setReportTypeFilter(e.target.value)}
                className="bg-transparent text-slate-200 font-medium focus:outline-none cursor-pointer"
              >
                <option value="all" className="bg-slate-950">All Types</option>
                <option value="Project Report" className="bg-slate-950">Project Report</option>
                <option value="AI Agent Report" className="bg-slate-950">AI Agent Report</option>
                <option value="Executive Summary" className="bg-slate-950">Executive Summary</option>
                <option value="Research Report" className="bg-slate-950">Research Report</option>
                <option value="Risk Report" className="bg-slate-950">Risk Report</option>
                <option value="Performance Report" className="bg-slate-950">Performance Report</option>
              </select>
            </div>

            {/* Admin User Filter Dropdown */}
            {isAdmin && uniqueOwners.length > 0 && (
              <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
                <User className="w-3.5 h-3.5 text-amber-400" />
                <span className="text-slate-400 font-semibold">User:</span>
                <select
                  value={adminUserFilter}
                  onChange={(e) => setAdminUserFilter(e.target.value)}
                  className="bg-transparent text-slate-200 font-medium focus:outline-none cursor-pointer"
                >
                  <option value="all" className="bg-slate-950">All Users ({reports.length})</option>
                  {uniqueOwners.map((owner) => {
                    const count = reports.filter((r) => r.generated_by === owner || r.user_id === owner).length;
                    return (
                      <option key={owner} value={owner} className="bg-slate-950">
                        {owner} ({count})
                      </option>
                    );
                  })}
                </select>
              </div>
            )}
          </div>

          {/* Sort Dropdown */}
          <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
            <ArrowUpDown className="w-3.5 h-3.5 text-indigo-400" />
            <span className="text-slate-400 font-semibold">Sort:</span>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="bg-transparent text-slate-200 font-medium focus:outline-none cursor-pointer"
            >
              <option value="newest" className="bg-slate-950">Newest First</option>
              <option value="oldest" className="bg-slate-950">Oldest First</option>
              <option value="title" className="bg-slate-950">Title A-Z</option>
            </select>
          </div>
        </CardContent>
      </Card>

      {/* Main Reports Stream */}
      {isLoading ? (
        <div className="p-16 text-center text-slate-400 flex items-center justify-center gap-2">
          <Loader2 className="w-6 h-6 animate-spin text-purple-400" />
          <span>Loading Reports Library from SuperDocs...</span>
        </div>
      ) : filteredReports.length === 0 ? (
        <Card className="glass-panel p-12 text-center">
          <FileSpreadsheet className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-300 font-semibold text-base">No reports found in Reports Library</p>
          <p className="text-slate-400 text-xs mt-1">
            Generate a report from the Project Report page or execute the AI Agent to automatically populate your library.
          </p>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredReports.map((rep) => {
            const badgeConfig = getReportTypeBadge(rep.report_type);
            const BadgeIcon = badgeConfig.icon;

            return (
              <Card
                key={rep.id}
                onClick={() => setSelectedReport(rep)}
                className="glass-card flex flex-col justify-between group cursor-pointer hover:border-purple-500/40 transition-all"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="p-2.5 rounded-xl bg-purple-500/15 border border-purple-500/30 text-purple-400">
                      <BadgeIcon className="w-5 h-5" />
                    </div>

                    <div className="flex items-center gap-1.5">
                      <Badge variant={badgeConfig.variant} className="text-[11px]">
                        {rep.report_type}
                      </Badge>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="w-6 h-6 text-slate-500 hover:text-rose-400"
                        onClick={(e) => handleDelete(rep.id, e)}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </Button>
                    </div>
                  </div>

                  <h3 className="text-base font-bold text-white line-clamp-1 group-hover:text-purple-300 transition-colors">
                    {rep.title}
                  </h3>

                  {isAdmin && rep.generated_by && (
                    <div className="flex items-center gap-1 text-[11px] text-amber-300 font-mono">
                      <User className="w-3 h-3 text-amber-400" />
                      <span>Author: {rep.generated_by}</span>
                    </div>
                  )}

                  <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80">
                    <p className="text-xs text-slate-300 line-clamp-3 leading-relaxed font-sans">
                      {rep.markdown_content.slice(0, 180).replace(/^[#\s•\-\*]+/g, '')}...
                    </p>
                  </div>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2 text-slate-400 text-[11px]">
                    <span className="font-mono">{rep.document_count} Doc(s)</span>
                    <span>•</span>
                    <span className="font-mono">{new Date(rep.generated_at).toLocaleDateString()}</span>
                  </div>

                  <div className="flex items-center gap-1">
                    {/* Open Inspector */}
                    <Button
                      variant="outline"
                      size="sm"
                      className="h-7 px-2 text-[11px] border-purple-500/40 text-purple-300 hover:bg-purple-950/60"
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedReport(rep);
                      }}
                    >
                      <Eye className="w-3 h-3 mr-1 text-purple-400" /> Open
                    </Button>

                    {/* Download MD */}
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-7 px-2 text-indigo-400"
                      onClick={(e) => handleDownloadMarkdown(rep, e)}
                    >
                      <FileCode className="w-3.5 h-3.5" />
                    </Button>

                    {/* Download PDF */}
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-7 px-2 text-slate-400"
                      onClick={(e) => handleDownloadPDF(rep, e)}
                    >
                      <Printer className="w-3.5 h-3.5" />
                    </Button>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Full Report Inspector Modal */}
      <Modal
        isOpen={!!selectedReport}
        onClose={() => setSelectedReport(null)}
        title={selectedReport?.title || 'Report Inspector'}
        className="max-w-4xl"
      >
        {selectedReport && (
          <div className="space-y-4 text-sm text-slate-300">
            {/* Metadata Banner */}
            <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-950/80 p-3.5 rounded-xl border border-slate-800 text-xs">
              <div className="flex items-center gap-2">
                <Badge variant="purple">{selectedReport.report_type}</Badge>
                <span className="text-slate-400">Author: <strong className="text-slate-200">{selectedReport.generated_by}</strong></span>
              </div>
              <div className="flex items-center gap-3 text-slate-400">
                <span>Generated: <strong className="text-slate-200">{new Date(selectedReport.generated_at).toLocaleString()}</strong></span>
                <span>Docs: <strong className="text-indigo-300 font-mono">{selectedReport.document_count}</strong></span>
              </div>
            </div>

            {/* Markdown Report Body */}
            <div className="bg-slate-950/90 p-6 rounded-2xl border border-slate-800 max-h-[60vh] overflow-y-auto">
              <MarkdownRenderer content={selectedReport.markdown_content} />
            </div>

            <div className="flex justify-between items-center pt-2">
              <Button
                variant="destructive"
                size="sm"
                onClick={(e) => handleDelete(selectedReport.id, e)}
              >
                <Trash2 className="w-3.5 h-3.5 mr-1" /> Delete Report
              </Button>

              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={() => setSelectedReport(null)}>
                  Close
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={(e) => handleDownloadMarkdown(selectedReport, e)}
                  className="border-purple-500/40 text-purple-300"
                >
                  <FileCode className="w-3.5 h-3.5 mr-1" /> Download Markdown
                </Button>
                <Button
                  variant="gradient"
                  size="sm"
                  onClick={(e) => handleDownloadPDF(selectedReport, e)}
                >
                  <Printer className="w-4 h-4 mr-1" /> Export PDF
                </Button>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
