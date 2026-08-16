import * as React from 'react';
import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  UploadCloud,
  FileText,
  FilePieChart,
  Bot,
  MessageSquare,
  BarChart3,
  Settings,
  Users,
  Crown,
  Sparkles,
  ChevronLeft,
  ChevronRight,
  PanelLeftClose,
  PanelLeftOpen,
  FolderKanban,
} from 'lucide-react';
import { cn } from './ui/utils';
import { useAuth } from '../context/AuthContext';

export function Sidebar() {
  const { isAdmin } = useAuth();
  const [isCollapsed, setIsCollapsed] = useState(false);

  const navItems = [
    { label: 'Dashboard', path: '/', icon: LayoutDashboard },
    { label: 'Import', path: '/import', icon: UploadCloud },
    { label: 'Documents', path: '/documents', icon: FileText },
    { label: 'File Manager', path: '/files', icon: FolderKanban, badge: 'New' },
    { label: 'Project Report', path: '/project-report', icon: FilePieChart },
    { label: 'AI Agent', path: '/agent', icon: Bot, badge: 'MCP Showcase' },
    { label: 'AI Chat', path: '/chat', icon: MessageSquare, badge: 'Pro' },
    { label: 'Reports', path: '/reports', icon: BarChart3 },
    { label: 'Settings', path: '/settings', icon: Settings },
  ];

  return (
    <aside
      className={cn(
        'flex-shrink-0 border-r border-slate-800/80 bg-slate-950/90 flex flex-col justify-between h-screen sticky top-0 backdrop-blur-xl z-20 transition-all duration-300 ease-in-out',
        isCollapsed ? 'w-20' : 'w-64'
      )}
    >
      <div>
        {/* Brand Header */}
        <div className="p-4 flex items-center justify-between border-b border-slate-800/80">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 via-purple-600 to-pink-500 flex items-center justify-center shadow-lg shadow-indigo-500/20 flex-shrink-0">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            {!isCollapsed && (
              <div className="truncate">
                <h1 className="font-bold text-base text-white tracking-wide font-heading truncate">
                  SuperDocs <span className="text-gradient">AI</span>
                </h1>
                <p className="text-[10px] text-slate-400 font-mono uppercase tracking-wider truncate">Research Studio</p>
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => setIsCollapsed(!isCollapsed)}
            title={isCollapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-900 border border-slate-800 transition-colors flex-shrink-0 ml-1"
          >
            {isCollapsed ? <PanelLeftOpen className="w-4 h-4 text-cyan-400" /> : <PanelLeftClose className="w-4 h-4 text-slate-400" />}
          </button>
        </div>

        {/* Navigation Section */}
        <nav className="p-3 space-y-1">
          {!isCollapsed && (
            <p className="px-3 py-2 text-[10px] font-semibold text-slate-500 uppercase tracking-widest">
              Main Menu
            </p>
          )}
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                title={isCollapsed ? item.label : undefined}
                className={({ isActive }) =>
                  cn(
                    'flex items-center rounded-lg text-sm font-medium transition-all group',
                    isCollapsed ? 'justify-center p-2.5' : 'justify-between px-3.5 py-2.5',
                    isActive
                      ? 'bg-indigo-600/15 text-indigo-400 border border-indigo-500/30 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/60'
                  )
                }
              >
                <div className="flex items-center gap-3">
                  <Icon className="w-4 h-4 transition-transform group-hover:scale-110 flex-shrink-0" />
                  {!isCollapsed && <span>{item.label}</span>}
                </div>
                {!isCollapsed && item.badge && (
                  <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-gradient-to-r from-purple-500 to-indigo-500 text-white shadow-xs truncate max-w-[90px]">
                    {item.badge}
                  </span>
                )}
              </NavLink>
            );
          })}

          {/* Admin Section (Visible only if logged-in user is an Admin) */}
          {isAdmin && (
            <div className="pt-3 mt-3 border-t border-slate-800/80">
              {!isCollapsed && (
                <p className="px-3 py-1.5 text-[10px] font-semibold text-amber-400/80 uppercase tracking-widest flex items-center gap-1">
                  <Crown className="w-3 h-3 text-amber-400" /> Admin Only
                </p>
              )}
              <NavLink
                to="/users"
                title={isCollapsed ? 'Users (Admin)' : undefined}
                className={({ isActive }) =>
                  cn(
                    'flex items-center rounded-lg text-sm font-medium transition-all group',
                    isCollapsed ? 'justify-center p-2.5' : 'justify-between px-3.5 py-2.5',
                    isActive
                      ? 'bg-purple-600/15 text-purple-300 border border-purple-500/30 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/60'
                  )
                }
              >
                <div className="flex items-center gap-3">
                  <Users className="w-4 h-4 text-purple-400 transition-transform group-hover:scale-110 flex-shrink-0" />
                  {!isCollapsed && <span>Users</span>}
                </div>
                {!isCollapsed && (
                  <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-purple-950 border border-purple-800/50 text-purple-300">
                    Admin
                  </span>
                )}
              </NavLink>
            </div>
          )}
        </nav>
      </div>

      {/* Footer Info Box */}
      <div className={cn('p-3 m-2.5 rounded-xl bg-slate-900/80 border border-slate-800/80', isCollapsed && 'flex flex-col items-center justify-center p-2.5')}>
        <div className={cn('flex items-center justify-between', !isCollapsed && 'mb-2')}>
          {!isCollapsed && <span className="text-xs font-semibold text-slate-300">MCP Server</span>}
          <span className="flex h-2.5 w-2.5 relative" title="MCP Server Connected">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
          </span>
        </div>
        {!isCollapsed && (
          <p className="text-[11px] text-slate-400 leading-snug">
            Connected to local FastAPI backend & MCP runner.
          </p>
        )}
      </div>
    </aside>
  );
}
