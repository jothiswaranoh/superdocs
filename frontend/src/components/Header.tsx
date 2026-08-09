import * as React from 'react';
import { useState } from 'react';
import { Search, Bell, Server, User, LogOut, Crown, ChevronDown } from 'lucide-react';
import { useHealth } from '../hooks/useHealth';
import { useAuth } from '../context/AuthContext';
import { Badge } from './ui/badge';
import { Input } from './ui/input';
import { Button } from './ui/button';
import { Modal } from './ui/modal';

export function Header() {
  const { data: health, isError } = useHealth();
  const { user, logout } = useAuth();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [showProfileModal, setShowProfileModal] = useState(false);

  return (
    <header className="h-16 border-b border-slate-800/80 bg-slate-950/70 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-10">
      {/* Search Input Bar */}
      <div className="relative w-80">
        <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
        <Input
          type="text"
          placeholder="Search documents, entities, reports..."
          className="pl-9 pr-4 h-9 bg-slate-900/60 border-slate-800 focus:border-indigo-500 text-xs"
        />
      </div>

      {/* Right Navbar Actions */}
      <div className="flex items-center gap-4">
        {/* Backend Health Indicator */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-900/80 border border-slate-800 text-xs">
          <Server className="w-3.5 h-3.5 text-indigo-400" />
          <span className="text-slate-400 hidden sm:inline">Backend:</span>
          {isError ? (
            <Badge variant="warning" className="py-0 px-1.5 text-[10px]">Disconnected</Badge>
          ) : (
            <Badge variant="success" className="py-0 px-1.5 text-[10px] uppercase">{health?.status || 'Connected'}</Badge>
          )}
        </div>

        {/* Notifications Button */}
        <button className="relative p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-900 transition-colors">
          <Bell className="w-4 h-4" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-indigo-500"></span>
        </button>

        {/* User Profile Pill & Dropdown */}
        {user && (
          <div className="relative pl-3 border-l border-slate-800">
            <button
              onClick={() => setDropdownOpen(!dropdownOpen)}
              className="flex items-center gap-3 p-1 rounded-xl hover:bg-slate-900/80 transition-colors text-left"
            >
              <img
                src={user.avatar_url || `https://api.dicebear.com/7.x/avataaars/svg?seed=${user.email}`}
                alt={user.full_name}
                className="w-8 h-8 rounded-full border border-slate-700 object-cover flex-shrink-0"
              />
              <div className="hidden md:block">
                <div className="flex items-center gap-1.5">
                  <p className="text-xs font-semibold text-slate-200">{user.full_name}</p>
                  {user.role === 'admin' && (
                    <Crown className="w-3 h-3 text-amber-400" />
                  )}
                </div>
                <p className="text-[10px] text-slate-400">{user.email}</p>
              </div>
              <ChevronDown className="w-3.5 h-3.5 text-slate-500 hidden md:block" />
            </button>

            {/* Dropdown Menu */}
            {dropdownOpen && (
              <div className="absolute right-0 mt-2 w-48 rounded-xl bg-slate-950 border border-slate-800 shadow-2xl p-1.5 space-y-1 z-50 animate-in fade-in duration-150">
                <button
                  onClick={() => {
                    setDropdownOpen(false);
                    setShowProfileModal(true);
                  }}
                  className="w-full flex items-center gap-2 px-3 py-2 text-xs font-medium text-slate-300 hover:text-white hover:bg-slate-900 rounded-lg transition-colors"
                >
                  <User className="w-3.5 h-3.5 text-indigo-400" /> Profile Details
                </button>

                <button
                  onClick={() => {
                    setDropdownOpen(false);
                    logout();
                  }}
                  className="w-full flex items-center gap-2 px-3 py-2 text-xs font-medium text-rose-300 hover:bg-rose-950/40 rounded-lg transition-colors"
                >
                  <LogOut className="w-3.5 h-3.5 text-rose-400" /> Logout Session
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* User Profile Details Modal (Centered in Viewport) */}
      <Modal
        isOpen={showProfileModal}
        onClose={() => setShowProfileModal(false)}
        title="User Profile Details"
        className="max-w-sm"
      >
        {user && (
          <div className="space-y-4 font-sans text-slate-300">
            <div className="flex items-center gap-3 pb-3 border-b border-slate-800">
              <img
                src={user.avatar_url || `https://api.dicebear.com/7.x/avataaars/svg?seed=${user.email}`}
                alt={user.full_name}
                className="w-12 h-12 rounded-full border-2 border-indigo-500/40 object-cover"
              />
              <div>
                <h3 className="text-base font-bold text-white">{user.full_name}</h3>
                <p className="text-xs text-slate-400">{user.email}</p>
              </div>
            </div>

            <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 text-xs space-y-2.5">
              <div className="flex justify-between items-center">
                <span className="text-slate-400">User ID:</span>
                <span className="font-mono text-indigo-300">{user.id}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Role:</span>
                <Badge variant={user.role === 'admin' ? 'purple' : 'outline'}>{user.role}</Badge>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Status:</span>
                <Badge variant={user.status === 'active' ? 'success' : 'danger'}>{user.status}</Badge>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Created At:</span>
                <span className="font-mono text-[11px] text-slate-300">{new Date(user.created_at).toLocaleDateString()}</span>
              </div>
            </div>

            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setShowProfileModal(false);
                logout();
              }}
              className="w-full border-rose-500/40 text-rose-300 hover:bg-rose-950/40"
            >
              <LogOut className="w-3.5 h-3.5 mr-1" /> Logout Session
            </Button>
          </div>
        )}
      </Modal>
    </header>
  );
}
