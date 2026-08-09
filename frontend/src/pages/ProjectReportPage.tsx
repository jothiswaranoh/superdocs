import * as React from 'react';
import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import {
  FilePieChart,
  BrainCircuit,
  ListTodo,
  ShieldCheck,
  AlertTriangle,
  Lightbulb,
  ArrowRightCircle,
  Loader2,
  RefreshCw,
  Sparkles,
  Calendar,
  CheckCircle2,
  Copy,
  Check,
  Download,
  FileCode,
  FileType,
  Database,
  Printer,
  FolderTree,
  Activity,
  Layers,
  Flag,
  Target,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { apiService } from '../services/api';
import { ProjectReportResponse, ProjectReport } from '../types';

export function ProjectReportPage() {
  const { data: reportResponse, isLoading, refetch } = useQuery<ProjectReportResponse>({
    queryKey: ['projectReport'],
    queryFn: () => apiService.getProjectReport(),
  });

  const [copied, setCopied] = useState(false);
  const [saveSuccessMsg, setSaveSuccessMsg] = useState<string | null>(null);

  const generateReportMutation = useMutation<ProjectReportResponse, Error, void>({
    mutationFn: () => apiService.generateProjectReport(),
    onSuccess: () => {
      refetch();
    },
  });

  const saveReportMutation = useMutation<{ success: boolean; message: string }, Error, ProjectReport>({
    mutationFn: (report) => apiService.saveReportToSuperdocs(report),
    onSuccess: (data) => {
      setSaveSuccessMsg(data.message);
      setTimeout(() => setSaveSuccessMsg(null), 4000);
    },
  });

  const report = reportResponse?.data;

  const handleCopyReport = () => {
    if (!report) return;
    navigator.clipboard.writeText(report.markdown_content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const handleDownloadMarkdown = () => {
    if (!report) return;
    const blob = new Blob([report.markdown_content], { type: 'text/markdown;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `${report.title.replace(/\s+/g, '_')}_Report.md`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleDownloadPDF = () => {
    window.print();
  };

  const handleSaveToSuperdocs = () => {
    if (!report) return;
    saveReportMutation.mutate(report);
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto pb-16 print:p-0 print:max-w-none">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 print:hidden">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white font-heading">Executive Project Report</h1>
            <Badge variant="purple" className="flex items-center gap-1 text-[11px]">
              <Database className="w-3 h-3 text-purple-300" /> SuperDocs Executive Synthesis
            </Badge>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Synthesized project-level analysis written from the perspective of a Senior Technical Project Manager.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="gradient"
            size="md"
            onClick={() => generateReportMutation.mutate()}
            disabled={generateReportMutation.isPending}
            className="from-indigo-600 to-purple-600 shadow-lg shadow-indigo-500/20"
          >
            {generateReportMutation.isPending ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin mr-1 text-purple-200" /> Synthesizing Report...
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-purple-200 mr-1" /> Generate Executive Report
              </>
            )}
          </Button>

          <Button variant="outline" size="sm" onClick={() => refetch()}>
            <RefreshCw className="w-4 h-4 text-indigo-400" /> Refresh
          </Button>
        </div>
      </div>

      {saveSuccessMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-950/40 border border-emerald-500/40 text-emerald-300 text-sm flex items-center gap-2 animate-in fade-in duration-200 print:hidden">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          <span>{saveSuccessMsg}</span>
        </div>
      )}

      {isLoading ? (
        <div className="p-16 text-center text-slate-400 flex items-center justify-center gap-2">
          <Loader2 className="w-6 h-6 animate-spin text-indigo-400" />
          <span>Synthesizing executive project report across unique documents...</span>
        </div>
      ) : !report ? (
        <Card className="glass-panel p-12 text-center">
          <FilePieChart className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-300 font-semibold text-base">No project report generated yet</p>
          <p className="text-slate-400 text-xs mt-1 max-w-md mx-auto">
            Click "Generate Executive Report" above to trigger SuperDocs AI synthesis across unique project documents.
          </p>
          <Button
            variant="gradient"
            size="sm"
            className="mt-4"
            onClick={() => generateReportMutation.mutate()}
          >
            Generate Executive Report Now
          </Button>
        </Card>
      ) : (
        <div className="space-y-6">
          {/* Action Buttons Toolbar */}
          <Card className="glass-panel print:hidden">
            <CardContent className="py-3 px-4 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <Calendar className="w-4 h-4 text-purple-400" />
                <span>Generated: <strong className="text-slate-200">{new Date(report.generated_at).toLocaleString()}</strong></span>
                {report.superdocs_report_id && (
                  <Badge variant="purple" className="ml-2 font-mono text-[10px]">
                    {report.superdocs_report_id}
                  </Badge>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleCopyReport}
                  className="h-8 text-xs border-slate-700 text-slate-300 hover:text-white"
                >
                  {copied ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-emerald-400 mr-1" /> Copied!
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5 text-indigo-400 mr-1" /> Copy Report
                    </>
                  )}
                </Button>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleDownloadMarkdown}
                  className="h-8 text-xs border-purple-500/40 text-purple-300 hover:bg-purple-950/40"
                >
                  <FileCode className="w-3.5 h-3.5 text-purple-400 mr-1" /> Download Markdown
                </Button>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleDownloadPDF}
                  className="h-8 text-xs border-indigo-500/40 text-indigo-300 hover:bg-indigo-950/40"
                >
                  <Printer className="w-3.5 h-3.5 text-indigo-400 mr-1" /> Download PDF
                </Button>

                <Button
                  variant="gradient"
                  size="sm"
                  onClick={handleSaveToSuperdocs}
                  disabled={saveReportMutation.isPending}
                  className="h-8 text-xs from-emerald-600 to-teal-600 shadow-xs"
                >
                  {saveReportMutation.isPending ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin mr-1" /> Saving...
                    </>
                  ) : (
                    <>
                      <Database className="w-3.5 h-3.5 text-emerald-200 mr-1" /> Save to SuperDocs
                    </>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Executive Markdown Report View */}
          <div className="glass-panel p-8 md:p-10 rounded-2xl border border-slate-800 space-y-8 bg-slate-950/80 print:bg-white print:text-black print:p-0 print:border-none">
            {/* Title Header */}
            <div className="border-b border-slate-800 pb-6 print:border-black">
              <h1 className="text-3xl font-extrabold text-white font-heading tracking-tight print:text-black">
                {report.title}
              </h1>
              <p className="text-sm text-slate-400 mt-1.5 print:text-gray-600">
                SuperDocs AI Executive Synthesis Report
              </p>
            </div>

            {/* 1. Executive Summary */}
            <section className="space-y-2">
              <h2 className="text-xl font-bold text-indigo-300 font-heading border-b border-slate-800/80 pb-1.5 print:text-indigo-900 print:border-gray-300">
                Executive Summary
              </h2>
              <div className="text-sm text-slate-200 leading-relaxed font-sans bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 whitespace-pre-wrap print:bg-gray-50 print:text-black print:border-gray-200">
                {report.executive_summary}
              </div>
            </section>

            {/* 2. Current Project Status */}
            <section className="space-y-2">
              <h2 className="text-xl font-bold text-indigo-300 font-heading border-b border-slate-800/80 pb-1.5 print:text-indigo-900 print:border-gray-300 flex items-center gap-2">
                <Activity className="w-5 h-5 text-indigo-400 print:hidden" /> Current Project Status
              </h2>
              <div className="text-sm text-slate-200 leading-relaxed font-sans bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 whitespace-pre-wrap print:bg-gray-50 print:text-black print:border-gray-200">
                {report.current_project_status}
              </div>
            </section>

            {/* 3. Key Themes */}
            <section className="space-y-2">
              <h2 className="text-xl font-bold text-indigo-300 font-heading border-b border-slate-800/80 pb-1.5 print:text-indigo-900 print:border-gray-300 flex items-center gap-2">
                <Layers className="w-5 h-5 text-indigo-400 print:hidden" /> Key Themes
              </h2>
              <ul className="space-y-2 pt-1">
                {report.key_themes.map((theme, idx) => (
                  <li
                    key={idx}
                    className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800 flex items-center gap-3 text-xs font-semibold text-slate-200 print:bg-gray-100 print:text-black print:border-gray-300"
                  >
                    <span className="text-indigo-400 font-bold">•</span>
                    <span>{theme}</span>
                  </li>
                ))}
              </ul>
            </section>

            {/* 4. Major Decisions */}
            <section className="space-y-2">
              <h2 className="text-xl font-bold text-indigo-300 font-heading border-b border-slate-800/80 pb-1.5 print:text-indigo-900 print:border-gray-300">
                Major Decisions
              </h2>
              <ul className="space-y-2.5 pt-1">
                {report.major_decisions.map((dec, idx) => (
                  <li
                    key={idx}
                    className="p-3.5 rounded-xl bg-purple-950/20 border border-purple-900/30 flex items-start gap-3 text-xs text-slate-200 print:bg-gray-50 print:text-black print:border-gray-300"
                  >
                    <ShieldCheck className="w-4 h-4 text-purple-400 flex-shrink-0 mt-0.5 print:text-purple-700" />
                    <span className="leading-relaxed">{dec}</span>
                  </li>
                ))}
              </ul>
            </section>

            {/* 5. Cross-document Action Items */}
            <section className="space-y-2">
              <h2 className="text-xl font-bold text-indigo-300 font-heading border-b border-slate-800/80 pb-1.5 print:text-indigo-900 print:border-gray-300">
                Cross-document Action Items
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                {report.cross_document_action_items.map((item, idx) => (
                  <div
                    key={idx}
                    className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800 flex items-start justify-between gap-3 print:bg-gray-50 print:text-black print:border-gray-300"
                  >
                    <div className="flex items-start gap-2.5 min-w-0">
                      <ListTodo className="w-4 h-4 text-emerald-400 flex-shrink-0 mt-0.5 print:text-emerald-700" />
                      <div className="min-w-0">
                        <p className="text-xs font-semibold text-slate-200 leading-snug print:text-black">{item.task}</p>
                        {item.owner && (
                          <span className="text-[11px] text-indigo-300 font-medium mt-0.5 block print:text-indigo-800">
                            Owner: {item.owner}
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-1 flex-shrink-0">
                      <Badge
                        variant={item.priority === 'High' ? 'warning' : 'purple'}
                        className="text-[10px] py-0 font-semibold"
                      >
                        {item.priority || 'Medium'}
                      </Badge>
                      {item.due_date && (
                        <span className="text-[10px] font-mono text-amber-300 bg-amber-950/40 px-1.5 py-0.5 rounded border border-amber-900/40 print:text-black print:bg-gray-200">
                          Due: {item.due_date}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {/* 6. Risks */}
            <section className="space-y-2">
              <h2 className="text-xl font-bold text-indigo-300 font-heading border-b border-slate-800/80 pb-1.5 print:text-indigo-900 print:border-gray-300">
                Risks
              </h2>
              <ul className="space-y-2.5 pt-1">
                {report.risks.map((risk, idx) => (
                  <li
                    key={idx}
                    className="p-3.5 rounded-xl bg-rose-950/20 border border-rose-900/30 flex items-start gap-3 text-xs text-slate-200 print:bg-gray-50 print:text-black print:border-gray-300"
                  >
                    <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0 mt-0.5 print:text-rose-700" />
                    <span className="leading-relaxed">{risk}</span>
                  </li>
                ))}
              </ul>
            </section>

            {/* 7. Recommendations */}
            <section className="space-y-2">
              <h2 className="text-xl font-bold text-indigo-300 font-heading border-b border-slate-800/80 pb-1.5 print:text-indigo-900 print:border-gray-300">
                Recommendations
              </h2>
              <ul className="space-y-2.5 pt-1">
                {report.recommendations.map((rec, idx) => (
                  <li
                    key={idx}
                    className="p-3.5 rounded-xl bg-amber-950/20 border border-amber-900/30 flex items-start gap-3 text-xs text-slate-200 print:bg-gray-50 print:text-black print:border-gray-300"
                  >
                    <Lightbulb className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5 print:text-amber-700" />
                    <span className="leading-relaxed">{rec}</span>
                  </li>
                ))}
              </ul>
            </section>

            {/* 8. Next Milestones */}
            <section className="space-y-2">
              <h2 className="text-xl font-bold text-indigo-300 font-heading border-b border-slate-800/80 pb-1.5 print:text-indigo-900 print:border-gray-300 flex items-center gap-2">
                <Target className="w-5 h-5 text-indigo-400 print:hidden" /> Next Milestones
              </h2>
              <ul className="space-y-2.5 pt-1">
                {report.next_milestones.map((ms, idx) => (
                  <li
                    key={idx}
                    className="p-3.5 rounded-xl bg-cyan-950/20 border border-cyan-900/30 flex items-start gap-3 text-xs text-slate-200 print:bg-gray-50 print:text-black print:border-gray-300"
                  >
                    <Flag className="w-4 h-4 text-cyan-400 flex-shrink-0 mt-0.5 print:text-cyan-700" />
                    <span className="leading-relaxed">{ms}</span>
                  </li>
                ))}
              </ul>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
