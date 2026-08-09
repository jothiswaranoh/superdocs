import * as React from 'react';
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Users,
  ShieldCheck,
  ShieldAlert,
  UserCheck,
  UserX,
  Trash2,
  Eye,
  Crown,
  User,
  Loader2,
  RefreshCw,
  Calendar,
  Mail,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { apiService } from '../services/api';
import { UserProfile, UserListResponse } from '../types';

export function UsersPage() {
  const queryClient = useQueryClient();
  const [selectedUser, setSelectedUser] = useState<UserProfile | null>(null);

  const { data: userListResponse, isLoading, refetch } = useQuery<UserListResponse>({
    queryKey: ['usersList'],
    queryFn: () => apiService.getUsers(),
  });

  const updateStatusMutation = useMutation<UserProfile, Error, { userId: string; status: 'active' | 'disabled' }>({
    mutationFn: ({ userId, status }) => apiService.updateUserStatus(userId, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['usersList'] });
    },
  });

  const updateRoleMutation = useMutation<UserProfile, Error, { userId: string; role: 'user' | 'admin' }>({
    mutationFn: ({ userId, role }) => apiService.updateUserRole(userId, role),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['usersList'] });
    },
  });

  const deleteUserMutation = useMutation<{ success: boolean; message: string }, Error, string>({
    mutationFn: (userId) => apiService.deleteUser(userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['usersList'] });
      setSelectedUser(null);
    },
  });

  const users = userListResponse?.data || [];

  const handleToggleStatus = (u: UserProfile) => {
    const nextStatus = u.status === 'active' ? 'disabled' : 'active';
    updateStatusMutation.mutate({ userId: u.id, status: nextStatus });
  };

  const handleToggleRole = (u: UserProfile) => {
    const nextRole = u.role === 'admin' ? 'user' : 'admin';
    updateRoleMutation.mutate({ userId: u.id, role: nextRole });
  };

  const handleDeleteUser = (u: UserProfile) => {
    if (window.confirm(`Are you sure you want to delete user '${u.full_name}' (${u.email}) from SuperDocs?`)) {
      deleteUserMutation.mutate(u.id);
    }
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-16">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white font-heading">User Management</h1>
            <Badge variant="purple" className="flex items-center gap-1 text-[11px]">
              <Crown className="w-3 h-3 text-amber-300" /> Admin Panel
            </Badge>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Manage SuperDocs user accounts, role permissions, and status toggles.
          </p>
        </div>

        <Button variant="outline" size="sm" onClick={() => refetch()}>
          <RefreshCw className="w-4 h-4 text-indigo-400 mr-1" /> Refresh Users
        </Button>
      </div>

      {/* Users Table Card */}
      <Card className="glass-panel border border-slate-800">
        <CardHeader className="pb-3 flex flex-row items-center justify-between">
          <div>
            <CardTitle className="text-base font-bold text-white flex items-center gap-2">
              <Users className="w-5 h-5 text-indigo-400" /> Registered SuperDocs Users ({users.length})
            </CardTitle>
            <CardDescription className="text-xs text-slate-400 mt-0.5">
              SuperDocs API Source of Truth Repository
            </CardDescription>
          </div>
        </CardHeader>

        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-12 text-center text-slate-400 flex items-center justify-center gap-2">
              <Loader2 className="w-5 h-5 animate-spin text-indigo-400" />
              <span>Loading user directory from SuperDocs...</span>
            </div>
          ) : users.length === 0 ? (
            <div className="p-12 text-center text-slate-400">No users found.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-950/80 uppercase text-[10px] font-bold text-slate-400 border-y border-slate-800 tracking-wider">
                  <tr>
                    <th className="px-5 py-3.5">User</th>
                    <th className="px-5 py-3.5">Role</th>
                    <th className="px-5 py-3.5">Status</th>
                    <th className="px-5 py-3.5">Created At</th>
                    <th className="px-5 py-3.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-sans">
                  {users.map((u) => (
                    <tr key={u.id} className="hover:bg-slate-900/50 transition-colors group">
                      <td className="px-5 py-4">
                        <div className="flex items-center gap-3">
                          <img
                            src={u.avatar_url || `https://api.dicebear.com/7.x/avataaars/svg?seed=${u.email}`}
                            alt={u.full_name}
                            className="w-8 h-8 rounded-full border border-slate-700 object-cover flex-shrink-0"
                          />
                          <div>
                            <p className="font-semibold text-slate-100">{u.full_name}</p>
                            <p className="text-[11px] text-slate-400">{u.email}</p>
                          </div>
                        </div>
                      </td>

                      <td className="px-5 py-4">
                        {u.role === 'admin' ? (
                          <Badge variant="purple" className="flex items-center gap-1 w-fit text-[10px]">
                            <Crown className="w-3 h-3 text-amber-300" /> Admin
                          </Badge>
                        ) : (
                          <Badge variant="outline" className="w-fit text-[10px] text-slate-400 border-slate-700">
                            <User className="w-3 h-3 mr-1 text-slate-400" /> User
                          </Badge>
                        )}
                      </td>

                      <td className="px-5 py-4">
                        {u.status === 'active' ? (
                          <Badge variant="success" className="flex items-center gap-1 w-fit text-[10px]">
                            <CheckCircle2 className="w-3 h-3" /> Active
                          </Badge>
                        ) : (
                          <Badge variant="danger" className="flex items-center gap-1 w-fit text-[10px]">
                            <XCircle className="w-3 h-3" /> Disabled
                          </Badge>
                        )}
                      </td>

                      <td className="px-5 py-4 text-slate-400 font-mono text-[11px]">
                        {new Date(u.created_at).toLocaleDateString()}
                      </td>

                      <td className="px-5 py-4 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          {/* View Modal Action */}
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setSelectedUser(u)}
                            className="h-7 px-2 text-[11px] border-slate-700"
                            title="View Profile Details"
                          >
                            <Eye className="w-3.5 h-3.5 text-indigo-400" />
                          </Button>

                          {/* Enable / Disable Action */}
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleToggleStatus(u)}
                            disabled={updateStatusMutation.isPending}
                            className={`h-7 px-2 text-[11px] ${
                              u.status === 'active'
                                ? 'border-amber-500/40 text-amber-300 hover:bg-amber-950/40'
                                : 'border-emerald-500/40 text-emerald-300 hover:bg-emerald-950/40'
                            }`}
                            title={u.status === 'active' ? 'Disable User' : 'Enable User'}
                          >
                            {u.status === 'active' ? (
                              <UserX className="w-3.5 h-3.5" />
                            ) : (
                              <UserCheck className="w-3.5 h-3.5" />
                            )}
                          </Button>

                          {/* Change Role Action */}
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleToggleRole(u)}
                            disabled={updateRoleMutation.isPending}
                            className="h-7 px-2 text-[11px] border-purple-500/40 text-purple-300 hover:bg-purple-950/40"
                            title={`Make ${u.role === 'admin' ? 'User' : 'Admin'}`}
                          >
                            <ShieldCheck className="w-3.5 h-3.5" />
                          </Button>

                          {/* Delete Action */}
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleDeleteUser(u)}
                            disabled={deleteUserMutation.isPending}
                            className="h-7 px-2 text-[11px] border-rose-500/40 text-rose-300 hover:bg-rose-950/40"
                            title="Delete User"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* View User Modal */}
      {selectedUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md animate-in fade-in duration-200">
          <Card className="w-full max-w-md glass-panel border border-slate-800 shadow-2xl relative">
            <CardHeader className="pb-3 flex flex-row items-center justify-between">
              <div className="flex items-center gap-3">
                <img
                  src={selectedUser.avatar_url || `https://api.dicebear.com/7.x/avataaars/svg?seed=${selectedUser.email}`}
                  alt={selectedUser.full_name}
                  className="w-12 h-12 rounded-full border-2 border-indigo-500/40 object-cover"
                />
                <div>
                  <CardTitle className="text-base font-bold text-white">{selectedUser.full_name}</CardTitle>
                  <CardDescription className="text-xs text-slate-400">{selectedUser.email}</CardDescription>
                </div>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setSelectedUser(null)}
                className="h-7 w-7 p-0 border-slate-700 text-slate-400"
              >
                ✕
              </Button>
            </CardHeader>

            <CardContent className="space-y-3 pt-2 text-xs">
              <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2">
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">User ID:</span>
                  <span className="font-mono text-indigo-300">{selectedUser.id}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Role:</span>
                  <Badge variant={selectedUser.role === 'admin' ? 'purple' : 'outline'}>
                    {selectedUser.role}
                  </Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Account Status:</span>
                  <Badge variant={selectedUser.status === 'active' ? 'success' : 'danger'}>
                    {selectedUser.status}
                  </Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Joined SuperDocs:</span>
                  <span className="font-mono text-slate-300">{new Date(selectedUser.created_at).toLocaleString()}</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
