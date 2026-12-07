import React, { useState, useEffect, useCallback } from 'react';
import { X, Search, ShieldCheck, Ban, UserCog } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';

interface Props {
  programmes: { id: number; code: string; name: string }[];
  currentAdminId: string;
  isSuperAdmin: boolean;
  onFeedback: (msg: string) => void;
}

const getCsrfToken = (): string => {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
};

export const UserManagementSection: React.FC<Props> = ({
  programmes,
  currentAdminId,
  isSuperAdmin,
  onFeedback,
}) => {
  const [users, setUsers] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [q, setQ] = useState('');
  const [programme, setProgramme] = useState('ALL');
  const [role, setRole] = useState('ALL');
  const [verified, setVerified] = useState('ALL');
  const [status, setStatus] = useState('ALL');
  const [joiningBatch, setJoiningBatch] = useState('');
  const [graduationYear, setGraduationYear] = useState('');

  const [selectedUser, setSelectedUser] = useState<any | null>(null);
  const [auditHistory, setAuditHistory] = useState<any[]>([]);
  const [actionReason, setActionReason] = useState('');
  const [editFirst, setEditFirst] = useState('');
  const [editLast, setEditLast] = useState('');
  const [editProgId, setEditProgId] = useState('');
  const [editGradOverride, setEditGradOverride] = useState('');

  const loadUsers = useCallback(async () => {
    const params = new URLSearchParams({ page: String(page), pageSize: '15' });
    if (q.trim()) params.set('q', q.trim());
    if (programme !== 'ALL') params.set('programme', programme);
    if (role !== 'ALL') params.set('role', role);
    if (verified !== 'ALL') params.set('verified', verified);
    if (status !== 'ALL') params.set('status', status);
    if (joiningBatch.trim()) params.set('joiningBatch', joiningBatch.trim());
    if (graduationYear.trim()) params.set('graduationYear', graduationYear.trim());

    const res = await fetch(`/api/v1/admin/users/?${params.toString()}`, { credentials: 'include' });
    if (res.ok) {
      const data = await res.json();
      setUsers(data.users || []);
      setTotal(data.total || 0);
      setTotalPages(data.totalPages || 1);
    }
  }, [page, q, programme, role, verified, status, joiningBatch, graduationYear]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const openDetail = async (userId: string) => {
    const res = await fetch(`/api/v1/admin/users/${userId}/`, { credentials: 'include' });
    if (res.ok) {
      const data = await res.json();
      setSelectedUser(data.user);
      setAuditHistory(data.auditHistory || []);
      setEditFirst(data.user.firstName || '');
      setEditLast(data.user.lastName || '');
      setEditProgId(data.user.programmeId ? String(data.user.programmeId) : '');
      setEditGradOverride(data.user.graduationYearOverride ? String(data.user.graduationYearOverride) : '');
      setActionReason('');
    }
  };

  const runAction = async (url: string, method: string, body: unknown) => {
    const res = await fetch(url, {
      method,
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      onFeedback(data.error || 'Action failed');
      return false;
    }
    onFeedback('User updated successfully.');
    await loadUsers();
    if (selectedUser) await openDetail(selectedUser.id);
    return true;
  };

  const canModifyTarget = (u: any) => !(u.isSuperuser && !isSuperAdmin);

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <h1 className="text-xl font-bold text-navy-800">User Management ({total})</h1>
      </div>

      {/* Search & Filters */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        <div className="relative sm:col-span-2">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
          <input
            className="cp-input text-xs pl-8"
            placeholder="Search name, username, email, student ID..."
            value={q}
            onChange={(e) => { setPage(1); setQ(e.target.value); }}
          />
        </div>
        <select className="cp-select text-xs" value={programme} onChange={(e) => { setPage(1); setProgramme(e.target.value); }}>
          <option value="ALL">All Programmes</option>
          {programmes.map((p) => <option key={p.id} value={p.code}>{p.code}</option>)}
        </select>
        <select className="cp-select text-xs" value={role} onChange={(e) => { setPage(1); setRole(e.target.value); }}>
          <option value="ALL">All Account Types</option>
          <option value="STUDENT">Registered User</option>
          <option value="ALUMNI_CONTRIBUTOR">Alumni</option>
          <option value="ADMINISTRATOR">Admin (Placement Cell)</option>
        </select>
        <select className="cp-select text-xs" value={verified} onChange={(e) => { setPage(1); setVerified(e.target.value); }}>
          <option value="ALL">All Verification</option>
          <option value="VERIFIED">Verified</option>
          <option value="UNVERIFIED">Unverified</option>
        </select>
        <select className="cp-select text-xs" value={status} onChange={(e) => { setPage(1); setStatus(e.target.value); }}>
          <option value="ALL">All Status</option>
          <option value="ACTIVE">Active</option>
          <option value="BANNED">Banned</option>
        </select>
        <input className="cp-input text-xs" placeholder="Joining Batch (e.g. 2023)" value={joiningBatch} onChange={(e) => { setPage(1); setJoiningBatch(e.target.value); }} />
        <input className="cp-input text-xs" placeholder="Expected Graduation Year (e.g. 2027)" value={graduationYear} onChange={(e) => { setPage(1); setGraduationYear(e.target.value); }} />
      </div>

      {/* Table */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="p-3 font-semibold">User</th>
              <th className="p-3 font-semibold">Student ID / Batch</th>
              <th className="p-3 font-semibold">Programme / Grad</th>
              <th className="p-3 font-semibold">Account Type</th>
              <th className="p-3 font-semibold">Status</th>
              <th className="p-3 font-semibold text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {users.map((u) => (
              <tr key={u.id} className="hover:bg-slate-50/70">
                <td className="p-3">
                  <div className="font-semibold text-slate-900">{u.fullName || u.username}</div>
                  <div className="text-slate-500 font-mono text-[11px]">{u.username}</div>
                  <div className="text-slate-500 text-[11px]">{u.email || '—'}</div>
                </td>
                <td className="p-3 tabular-nums">
                  <div>{u.studentId || '—'}</div>
                  <div className="text-slate-500 text-[11px]">{u.joiningBatch ? `Batch ${u.joiningBatch}` : 'Non-student'}</div>
                </td>
                <td className="p-3">
                  <div>{u.programmeCode || '—'}</div>
                  <div className="text-slate-500 text-[11px] tabular-nums">{u.expectedGraduationYear ? `Grad ${u.expectedGraduationYear}` : '—'}</div>
                </td>
                <td className="p-3">
                  <Badge variant="brand" size="sm">
                    {u.accountType === 'ALUMNI_CONTRIBUTOR'
                      ? 'Alumni'
                      : u.accountType === 'ADMINISTRATOR' || u.accountType === 'SUPER_ADMINISTRATOR'
                        ? 'Admin (Placement Cell)'
                        : u.accountType === 'MODERATOR'
                          ? 'Admin (Moderator)'
                          : 'Registered User'}
                  </Badge>
                </td>
                <td className="p-3 space-x-1">
                  {u.isBanned ? <Badge variant="danger" size="sm">Banned</Badge> : <Badge variant="success" size="sm">Active</Badge>}
                  {u.isVerified && <Badge variant="neutral" size="sm">Verified</Badge>}
                </td>
                <td className="p-3 text-right">
                  <Button size="sm" variant="secondary" onClick={() => openDetail(u.id)}>
                    Manage
                  </Button>
                </td>
              </tr>
            ))}
            {users.length === 0 && (
              <tr>
                <td colSpan={6} className="p-6 text-center text-slate-500">No users match the current filters.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between text-xs text-slate-600">
        <span>Page {page} of {totalPages}</span>
        <div className="flex gap-2">
          <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</Button>
          <Button size="sm" variant="secondary" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</Button>
        </div>
      </div>

      {/* User Detail Drawer */}
      {selectedUser && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex justify-end">
          <div className="w-full max-w-lg bg-white h-full overflow-y-auto p-6 space-y-6 border-l border-slate-200">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div>
                <h2 className="text-base font-bold text-navy-800">{selectedUser.fullName || selectedUser.username}</h2>
                <p className="text-xs text-slate-500 font-mono">{selectedUser.username}</p>
              </div>
              <button type="button" onClick={() => setSelectedUser(null)} className="p-1.5 rounded hover:bg-slate-100">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 p-3 rounded-md border border-slate-200">
              <div><span className="text-slate-500">Email:</span> <div className="font-medium">{selectedUser.email || '—'}</div></div>
              <div><span className="text-slate-500">Student ID:</span> <div className="font-medium tabular-nums">{selectedUser.studentId || '—'}</div></div>
              <div><span className="text-slate-500">Joined:</span> <div className="font-medium">{selectedUser.dateJoined ? new Date(selectedUser.dateJoined).toLocaleDateString() : '—'}</div></div>
              <div><span className="text-slate-500">Last Login:</span> <div className="font-medium">{selectedUser.lastLogin ? new Date(selectedUser.lastLogin).toLocaleDateString() : 'Never'}</div></div>
              <div><span className="text-slate-500">1-Time Name Edit:</span> <div className="font-medium">{selectedUser.canSelfEditName ? 'Available' : 'Consumed'}</div></div>
              <div><span className="text-slate-500">Contributions:</span> <div className="font-medium tabular-nums">{selectedUser.contributions.experiences} Exp / {selectedUser.contributions.reviews} Rev / {selectedUser.contributions.resources} Res</div></div>
            </div>

            {canModifyTarget(selectedUser) && (
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Audit Reason (required for sensitive actions)</label>
                  <input className="cp-input text-xs" placeholder="Enter reason for audit log..." value={actionReason} onChange={(e) => setActionReason(e.target.value)} />
                </div>

                {/* Name Correction */}
                <div className="border border-slate-200 rounded-md p-3 space-y-2">
                  <div className="text-xs font-bold text-navy-800 flex items-center gap-1.5"><UserCog className="w-3.5 h-3.5" /> Name Correction</div>
                  <div className="grid grid-cols-2 gap-2">
                    <input className="cp-input text-xs" placeholder="First Name" value={editFirst} onChange={(e) => setEditFirst(e.target.value)} />
                    <input className="cp-input text-xs" placeholder="Last Name" value={editLast} onChange={(e) => setEditLast(e.target.value)} />
                  </div>
                  <Button size="sm" variant="secondary" onClick={() => runAction(`/api/v1/admin/users/${selectedUser.id}/name/`, 'PATCH', { firstName: editFirst, lastName: editLast, reason: actionReason || 'Admin correction' })}>
                    Update Name
                  </Button>
                </div>

                {/* Academic Correction */}
                <div className="border border-slate-200 rounded-md p-3 space-y-2">
                  <div className="text-xs font-bold text-navy-800">Academic Programme &amp; Graduation Override</div>
                  <div className="grid grid-cols-2 gap-2">
                    <select className="cp-select text-xs" value={editProgId} onChange={(e) => setEditProgId(e.target.value)}>
                      <option value="">No Programme</option>
                      {programmes.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                    </select>
                    <input className="cp-input text-xs" type="number" placeholder="Expected Graduation Year Override" value={editGradOverride} onChange={(e) => setEditGradOverride(e.target.value)} />
                  </div>
                  <Button size="sm" variant="secondary" onClick={() => runAction(`/api/v1/admin/users/${selectedUser.id}/academic/`, 'PATCH', { programmeId: editProgId || null, graduationYearOverride: editGradOverride || null, reason: actionReason })}>
                    Save Academic Correction
                  </Button>
                </div>

                {/* Role & Ban */}
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" variant="secondary" leftIcon={<ShieldCheck className="w-3.5 h-3.5" />} onClick={() => runAction(`/api/v1/admin/users/${selectedUser.id}/moderator/`, 'POST', {})}>
                    {selectedUser.isModerator ? 'Revoke Moderator' : 'Assign Moderator'}
                  </Button>
                  {selectedUser.id !== currentAdminId && (
                    <Button size="sm" variant={selectedUser.isBanned ? 'primary' : 'danger'} leftIcon={<Ban className="w-3.5 h-3.5" />} onClick={() => runAction(`/api/v1/admin/users/${selectedUser.id}/ban/`, 'POST', { reason: actionReason })}>
                      {selectedUser.isBanned ? 'Unban User' : 'Ban User'}
                    </Button>
                  )}
                </div>
              </div>
            )}

            {/* Audit History */}
            <div className="space-y-2 border-t border-slate-200 pt-3">
              <div className="text-xs font-bold text-navy-800">Administrative History</div>
              {auditHistory.length === 0 ? (
                <p className="text-xs text-slate-400">No administrative actions recorded for this user.</p>
              ) : (
                auditHistory.map((h) => (
                  <div key={h.id} className="text-[11px] text-slate-600 border-b border-slate-100 pb-1.5">
                    <span className="font-mono font-semibold text-navy-800">{h.action}</span> • {new Date(h.createdAt).toLocaleString()}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
