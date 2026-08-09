import * as React from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  FolderKanban,
  FileSpreadsheet,
  Cpu,
  ArrowUpRight,
  UploadCloud,
  Sparkles,
  Search,
  CheckCircle2,
  Clock,
  Zap,
  Lock,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { useDocuments } from '../hooks/useDocuments';
import { useAuth } from '../context/AuthContext';

export function HomePage() {
  const { user, isAdmin } = useAuth();
  const { data: docsResponse } = useDocuments();
  const totalDocs = docsResponse?.total_count || 0;

  const statCards = [
    {
      title: isAdmin ? 'All Documents' : 'My Documents',
      value: totalDocs.toString(),
      change: 'User isolated storage',
      icon: FileText,
      color: 'from-blue-500/20 to-indigo-500/20 border-indigo-500/30 text-indigo-400',
    },
    {
      title: 'Collections',
      value: '14',
      change: '3 new projects',
      icon: FolderKanban,
      color: 'from-purple-500/20 to-pink-500/20 border-purple-500/30 text-purple-400',
    },
    {
      title: 'Reports Generated',
      value: '38',
      change: '8 auto-synthesized',
      icon: FileSpreadsheet,
      color: 'from-emerald-500/20 to-teal-500/20 border-emerald-500/30 text-emerald-400',
    },
    {
      title: 'AI Tasks',
      value: '24',
      change: '99.4% accuracy',
      icon: Cpu,
      color: 'from-amber-500/20 to-orange-500/20 border-amber-500/30 text-amber-400',
    },
  ];

  const recentActivities = [
    {
      id: 1,
      title: 'SuperDocs AI Architecture Whitepaper.pdf',
      type: 'Indexed Document',
      time: '12 mins ago',
      status: 'Completed',
      statusVariant: 'success' as const,
    },
    {
      id: 2,
      title: 'Quarterly Technical Research Report Q2',
      type: 'Generated Report',
      time: '1 hour ago',
      status: 'Ready',
      statusVariant: 'purple' as const,
    },
    {
      id: 3,
      title: 'MCP Semantic Search Query: "FastAPI vector index"',
      type: 'AI Chat Query',
      time: '3 hours ago',
      status: 'Processed',
      statusVariant: 'default' as const,
    },
  ];

  return (
    <div className="space-y-8">
      {/* Welcome Banner */}
      <div className="relative overflow-hidden rounded-2xl border border-indigo-500/20 bg-gradient-to-r from-indigo-950/70 via-slate-900 to-purple-950/70 p-6 md:p-8 backdrop-blur-xl">
        <div className="absolute right-0 top-0 -mt-10 -mr-10 h-64 w-64 rounded-full bg-indigo-500/10 blur-3xl"></div>
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <Badge variant="purple" className="mb-2">
              <Lock className="w-3 h-3 mr-1 text-purple-300" /> Multi-User Document Isolation Active
            </Badge>
            <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-white font-heading">
              Welcome back, <span className="text-gradient">{user?.full_name || 'Researcher'}</span>
            </h1>
            <p className="text-sm text-slate-300">
              {isAdmin
                ? 'Admin Workspace: View all user documents or filter files across individual accounts.'
                : `Showing strictly your isolated documents (${user?.email}). Upload files, query AI chat, and generate briefs for your own projects.`}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Link to="/import">
              <Button variant="gradient">
                <UploadCloud className="w-4 h-4" /> Import Document
              </Button>
            </Link>
            <Link to="/chat">
              <Button variant="outline">
                <Sparkles className="w-4 h-4 text-purple-400" /> Start AI Chat
              </Button>
            </Link>
          </div>
        </div>
      </div>

      {/* Dashboard Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {statCards.map((stat, i) => {
          const Icon = stat.icon;
          return (
            <Card key={i} className="glass-card relative overflow-hidden group">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-400">{stat.title}</span>
                <div className={`p-2.5 rounded-xl bg-gradient-to-br ${stat.color} border`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="mt-4">
                <p className="text-3xl font-extrabold text-white font-heading tracking-tight">{stat.value}</p>
                <p className="text-xs text-slate-400 mt-1 flex items-center gap-1">
                  <ArrowUpRight className="w-3 h-3 text-emerald-400" />
                  <span>{stat.change}</span>
                </p>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Grid: Quick Shortcuts & Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Activity Table */}
        <Card className="lg:col-span-2 glass-panel">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Recent Activity</CardTitle>
                <CardDescription>Live telemetry from SuperDocs indexing pipeline</CardDescription>
              </div>
              <Link to="/documents">
                <Button variant="ghost" size="sm">View All</Button>
              </Link>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {recentActivities.map((act) => (
                <div
                  key={act.id}
                  className="flex items-center justify-between p-3.5 rounded-lg bg-slate-900/60 border border-slate-800/80 hover:border-slate-700 transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-slate-800 text-indigo-400">
                      <Clock className="w-4 h-4" />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-slate-200 line-clamp-1">{act.title}</p>
                      <p className="text-xs text-slate-400">{act.type} • {act.time}</p>
                    </div>
                  </div>
                  <Badge variant={act.statusVariant}>{act.status}</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Quick Actions Panel */}
        <Card className="glass-panel flex flex-col justify-between">
          <div>
            <CardHeader>
              <CardTitle>Quick Actions</CardTitle>
              <CardDescription>Launch automated workflow tools</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <Link to="/import" className="block">
                <div className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 hover:border-indigo-500/50 transition-all flex items-center justify-between group">
                  <div className="flex items-center gap-3">
                    <UploadCloud className="w-4 h-4 text-indigo-400 group-hover:scale-110 transition-transform" />
                    <span className="text-sm font-medium text-slate-200">Upload New Files</span>
                  </div>
                  <ArrowUpRight className="w-4 h-4 text-slate-500 group-hover:text-white" />
                </div>
              </Link>
              <Link to="/reports" className="block">
                <div className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 hover:border-purple-500/50 transition-all flex items-center justify-between group">
                  <div className="flex items-center gap-3">
                    <FileSpreadsheet className="w-4 h-4 text-purple-400 group-hover:scale-110 transition-transform" />
                    <span className="text-sm font-medium text-slate-200">Generate Brief</span>
                  </div>
                  <ArrowUpRight className="w-4 h-4 text-slate-500 group-hover:text-white" />
                </div>
              </Link>
              <Link to="/chat" className="block">
                <div className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 hover:border-pink-500/50 transition-all flex items-center justify-between group">
                  <div className="flex items-center gap-3">
                    <Sparkles className="w-4 h-4 text-pink-400 group-hover:scale-110 transition-transform" />
                    <span className="text-sm font-medium text-slate-200">Ask SuperDocs Agent</span>
                  </div>
                  <ArrowUpRight className="w-4 h-4 text-slate-500 group-hover:text-white" />
                </div>
              </Link>
            </CardContent>
          </div>
          <div className="p-4 border-t border-slate-800/80 bg-slate-950/40 rounded-b-xl flex items-center gap-2 text-xs text-slate-400">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
            <span>FastAPI Server running on port 8000</span>
          </div>
        </Card>
      </div>
    </div>
  );
}
