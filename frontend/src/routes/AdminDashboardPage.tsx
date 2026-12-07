import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Building2,
  GraduationCap,
  Calendar,
  FileText,
  Users,
  LogOut,
  CheckCircle2,
  Plus,
  Layers,
  ClipboardList,
  LayoutGrid,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { BrandLogo } from '@/components/ui/BrandLogo';
import { Button } from '@/components/ui/Button';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { UserManagementSection } from '@/features/admin/UserManagementSection';
import { CompanyManagementSection } from '@/features/admin/CompanyManagementSection';
import { DriveManagementSection } from '@/features/admin/DriveManagementSection';

type AdminSection =
  | 'OVERVIEW'
  | 'COMPANIES'
  | 'PROGRAMMES'
  | 'CYCLES'
  | 'DRIVES'
  | 'MODERATION'
  | 'USERS'
  | 'AUDIT';

interface AdminSession {
  id: string;
  username: string;
  fullName: string;
  role: string;
  isSuperAdmin: boolean;
}

const getCsrfToken = (): string => {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
};

export const AdminDashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [admin, setAdmin] = useState<AdminSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [section, setSection] = useState<AdminSection>('OVERVIEW');
  const [feedback, setFeedback] = useState<string | null>(null);

  const [stats, setStats] = useState<Record<string, number>>({});
  const [programmes, setProgrammes] = useState<any[]>([]);
  const [cycles, setCycles] = useState<any[]>([]);
  const [modItems, setModItems] = useState<any>({ experiences: [], reviews: [], resources: [], proposals: [], alumni: [] });
  const [auditLogs, setAuditLogs] = useState<any[]>([]);

  // Forms
  const [progName, setProgName] = useState('');
  const [progCode, setProgCode] = useState('');
  const [progDuration, setProgDuration] = useState('4');
  const [cycleStart, setCycleStart] = useState('2026');
  const [cycleEnd, setCycleEnd] = useState('2027');
  const [cycleLabel, setCycleLabel] = useState('2026–27');

  const loadAll = useCallback(async () => {
    const [dashRes, progRes, cycRes, modRes] = await Promise.all([
      fetch('/api/v1/admin/overview/', { credentials: 'include' }),
      fetch('/api/v1/programmes/', { credentials: 'include' }),
      fetch('/api/v1/cycles/', { credentials: 'include' }),
      fetch('/api/v1/admin/moderation/items/', { credentials: 'include' }),
    ]);
    if (dashRes.ok) {
      const d = await dashRes.json();
      setStats(d.stats || {});
      setAuditLogs(d.auditLogs || []);
    }
    if (progRes.ok) setProgrammes((await progRes.json()).programmes || []);
    if (cycRes.ok) setCycles((await cycRes.json()).cycles || []);
    if (modRes.ok) setModItems(await modRes.json());
  }, []);

  useEffect(() => {
    fetch('/api/v1/admin/auth/me/', { credentials: 'include' })
      .then((r) => r.json())
      .then(async (data) => {
        if (!data.admin) {
          navigate('/admin/login', { replace: true });
          return;
        }
        setAdmin(data.admin);
        await loadAll();
      })
      .finally(() => setLoading(false));
  }, [navigate, loadAll]);

  const postJson = async (url: string, body: unknown) => {
    const res = await fetch(url, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      setFeedback(data.error || 'Operation failed');
      return false;
    }
    setFeedback('Saved successfully.');
    await loadAll();
    return true;
  };

  const handleLogout = async () => {
    await fetch('/api/v1/admin/auth/logout/', {
      method: 'POST',
      credentials: 'include',
      headers: { 'X-CSRFToken': getCsrfToken() },
    });
    navigate('/admin/login', { replace: true });
  };

  if (loading || !admin) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner size="lg" label="Loading Placement Cell Administration..." />
      </div>
    );
  }

  const navItems: { id: AdminSection; label: string; icon: React.ReactNode }[] = [
    { id: 'OVERVIEW', label: 'Overview', icon: <LayoutGrid className="w-4 h-4" /> },
    { id: 'COMPANIES', label: 'Companies', icon: <Building2 className="w-4 h-4" /> },
    { id: 'PROGRAMMES', label: 'Programmes', icon: <GraduationCap className="w-4 h-4" /> },
    { id: 'CYCLES', label: 'Recruitment Cycles', icon: <Calendar className="w-4 h-4" /> },
    { id: 'DRIVES', label: 'Campus Drives', icon: <Layers className="w-4 h-4" /> },
    { id: 'MODERATION', label: 'Moderation Queue', icon: <FileText className="w-4 h-4" /> },
    { id: 'USERS', label: 'Users & Roles', icon: <Users className="w-4 h-4" /> },
    { id: 'AUDIT', label: 'Audit Logs', icon: <ClipboardList className="w-4 h-4" /> },
  ];

  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      {/* Sidebar */}
      <aside className="w-full md:w-64 bg-navy-800 text-white flex flex-col shrink-0">
        <div className="p-4 border-b border-white/10 flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-md bg-white flex items-center justify-center p-1 shrink-0">
            <BrandLogo className="w-full h-full" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight">CampusPrep Admin</div>
            <div className="text-[11px] text-slate-300">Placement Cell Portal</div>
          </div>
        </div>

        <nav className="flex-1 p-2 space-y-0.5 overflow-x-auto md:overflow-visible flex md:block gap-1">
          {navItems.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setSection(item.id)}
              className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-md text-xs font-medium whitespace-nowrap transition-colors ${
                section === item.id
                  ? 'bg-brand-600 text-white'
                  : 'text-slate-300 hover:bg-white/10 hover:text-white'
              }`}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="p-3 border-t border-white/10 flex items-center justify-between text-xs">
          <div className="truncate">
            <div className="font-semibold truncate">{admin.username}</div>
            <div className="text-[11px] text-slate-400">Placement Cell Admin</div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            title="Admin Sign Out"
            className="p-1.5 rounded hover:bg-white/10 text-slate-300 hover:text-white"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8 space-y-6 overflow-y-auto">
        {feedback && (
          <div className="px-4 py-2.5 rounded-md bg-slate-100 border border-slate-200 text-xs text-slate-800 flex items-center justify-between">
            <span>{feedback}</span>
            <button type="button" onClick={() => setFeedback(null)} className="font-semibold text-brand-700">
              Dismiss
            </button>
          </div>
        )}

        {section === 'OVERVIEW' && (
          <div className="space-y-6">
            <h1 className="text-xl font-bold text-navy-800">Platform Overview</h1>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[
                { label: 'Companies', value: stats.companies ?? 0 },
                { label: 'Academic Programmes', value: stats.programmes ?? 0 },
                { label: 'Campus Drives', value: stats.drives ?? 0 },
                { label: 'Pending Moderation', value: stats.pendingModeration ?? 0 },
                { label: 'Open Reports', value: stats.openReports ?? 0 },
                { label: 'Pending Revisions', value: stats.pendingRevisions ?? 0 },
                { label: 'Registered Users', value: stats.users ?? 0 },
                { label: 'Recruitment Cycles', value: stats.cycles ?? 0 },
              ].map((s) => (
                <div key={s.label} className="bg-white border border-slate-200 rounded-lg p-4">
                  <div className="text-xs text-slate-500">{s.label}</div>
                  <div className="text-2xl font-bold text-navy-800 tabular-nums mt-1">{s.value}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {section === 'COMPANIES' && (
          <CompanyManagementSection onFeedback={setFeedback} onChanged={loadAll} />
        )}

        {section === 'PROGRAMMES' && (
          <div className="space-y-4">
            <h1 className="text-xl font-bold text-navy-800">Academic Programmes</h1>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (await postJson('/api/v1/admin/programmes/', { name: progName, code: progCode, durationYears: Number(progDuration) })) {
                  setProgName('');
                  setProgCode('');
                }
              }}
              className="bg-white border border-slate-200 rounded-lg p-4 grid grid-cols-1 sm:grid-cols-4 gap-2"
            >
              <input className="cp-input text-xs" placeholder="Name (B.Tech ICT)" value={progName} onChange={(e) => setProgName(e.target.value)} required />
              <input className="cp-input text-xs" placeholder="Code (BTECH_ICT)" value={progCode} onChange={(e) => setProgCode(e.target.value)} required />
              <input className="cp-input text-xs" type="number" min={1} max={10} value={progDuration} onChange={(e) => setProgDuration(e.target.value)} required />
              <Button type="submit" variant="primary" size="sm" leftIcon={<Plus className="w-3.5 h-3.5" />}>Add Programme</Button>
            </form>
            <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-100">
              {programmes.map((p) => (
                <div key={p.id} className="p-3 flex items-center justify-between text-xs">
                  <span><strong>{p.name}</strong> ({p.code})</span>
                  <span className="tabular-nums">{p.durationYears} years</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {section === 'CYCLES' && (
          <div className="space-y-4">
            <h1 className="text-xl font-bold text-navy-800">Recruitment Cycles</h1>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await postJson('/api/v1/admin/cycles/', { startYear: Number(cycleStart), endYear: Number(cycleEnd), label: cycleLabel });
              }}
              className="bg-white border border-slate-200 rounded-lg p-4 grid grid-cols-1 sm:grid-cols-4 gap-2"
            >
              <input className="cp-input text-xs" type="number" value={cycleStart} onChange={(e) => setCycleStart(e.target.value)} required />
              <input className="cp-input text-xs" type="number" value={cycleEnd} onChange={(e) => setCycleEnd(e.target.value)} required />
              <input className="cp-input text-xs" value={cycleLabel} onChange={(e) => setCycleLabel(e.target.value)} required />
              <Button type="submit" variant="primary" size="sm" leftIcon={<Plus className="w-3.5 h-3.5" />}>Add Cycle</Button>
            </form>
            <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-100">
              {cycles.map((c) => (
                <div key={c.id} className="p-3 flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <strong>{c.label}</strong>
                    {c.isCurrent && <Badge variant="success" size="sm" icon={<CheckCircle2 className="w-3 h-3" />}>Current</Badge>}
                  </div>
                  {!c.isCurrent && (
                    <Button variant="secondary" size="sm" onClick={() => postJson(`/api/v1/admin/cycles/${c.id}/set-current/`, {})}>
                      Set Current
                    </Button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {section === 'DRIVES' && (
          <DriveManagementSection
            programmes={programmes}
            cycles={cycles}
            onFeedback={setFeedback}
            onGoToCompanies={() => setSection('COMPANIES')}
          />
        )}

        {section === 'MODERATION' && (
          <div className="space-y-4">
            <h1 className="text-xl font-bold text-navy-800">Moderation Queue</h1>
            {[
              { key: 'experiences', type: 'experience', label: 'Pending Interview Experiences' },
              { key: 'reviews', type: 'review', label: 'Pending Company Reviews' },
              { key: 'resources', type: 'resource', label: 'Pending Preparation Resources' },
              { key: 'proposals', type: 'proposal', label: 'Pending Company Proposals' },
              { key: 'alumni', type: 'alumni', label: 'Pending Alumni Qualifications' },
            ].map((group) => (
              <div key={group.key} className="bg-white border border-slate-200 rounded-lg p-4 space-y-2">
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">{group.label}</h2>
                {(modItems[group.key] || []).length === 0 ? (
                  <p className="text-xs text-slate-400">No pending items.</p>
                ) : (
                  (modItems[group.key] || []).map((item: any) => (
                    <div key={item.id} className="py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs border-t border-slate-100">
                      <span className="min-w-0 break-words">{item.title || item.name || item.employer} — {item.author || item.proposer || item.user}</span>
                      <div className="flex gap-2 shrink-0">
                        <Button size="sm" variant="primary" onClick={() => postJson(`/api/v1/admin/moderation/${group.type}/${item.id}/`, { decision: 'APPROVED' })}>Approve</Button>
                        <Button size="sm" variant="secondary" onClick={() => postJson(`/api/v1/admin/moderation/${group.type}/${item.id}/`, { decision: 'REJECTED' })}>Reject</Button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            ))}
          </div>
        )}

        {section === 'USERS' && (
          <UserManagementSection
            programmes={programmes}
            currentAdminId={admin.id}
            isSuperAdmin={admin.isSuperAdmin}
            onFeedback={setFeedback}
          />
        )}

        {section === 'AUDIT' && (
          <div className="space-y-4">
            <h1 className="text-xl font-bold text-navy-800">Administrative Audit Logs</h1>
            <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-100">
              {auditLogs.map((log) => (
                <div key={log.id} className="p-3 flex items-center justify-between text-xs">
                  <div>
                    <span className="font-mono font-semibold text-navy-800">{log.action}</span>{' '}
                    <span className="text-slate-500">→ {log.targetType}:{log.targetId}</span>
                  </div>
                  <span className="text-slate-400 tabular-nums">{new Date(log.createdAt).toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
};
