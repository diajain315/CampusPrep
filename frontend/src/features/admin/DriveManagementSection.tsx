import React, { useState, useEffect, useCallback } from 'react';
import {
  Plus,
  Layers,
  ArrowLeft,
  ArrowUp,
  ArrowDown,
  Trash2,
  CheckCircle2,
  Briefcase,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';

interface Props {
  programmes: { id: number; code: string; name: string }[];
  cycles: { id: number; label: string; endYear: number }[];
  onFeedback: (msg: string) => void;
  onGoToCompanies: () => void;
}

const getCsrfToken = (): string => {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
};

export const DriveManagementSection: React.FC<Props> = ({
  programmes,
  cycles,
  onFeedback,
  onGoToCompanies,
}) => {
  const [companies, setCompanies] = useState<any[]>([]);
  const [drives, setDrives] = useState<any[]>([]);
  const [search, setSearch] = useState('');

  // Create drive form
  const [companyId, setCompanyId] = useState('');
  const [cycleId, setCycleId] = useState('');
  const [driveTitle, setDriveTitle] = useState('');

  // Selected drive workspace
  const [activeDrive, setActiveDrive] = useState<any | null>(null);

  // Add Job Role form
  const [roleTitle, setRoleTitle] = useState('');
  const [roleType, setRoleType] = useState<'FULL_TIME' | 'INTERNSHIP' | 'PPO'>('FULL_TIME');
  const [totalCtc, setTotalCtc] = useState('');
  const [baseSalary, setBaseSalary] = useState('');
  const [monthlyStipend, setMonthlyStipend] = useState('');
  const [jobLocation, setJobLocation] = useState('');
  const [selectedProgIds, setSelectedProgIds] = useState<number[]>([]);
  const [gradYearsText, setGradYearsText] = useState('');

  // Add Round form per role
  const [roundName, setRoundName] = useState('');
  const [roundType, setRoundType] = useState('TECHNICAL_INTERVIEW');
  const [roundDifficulty, setRoundDifficulty] = useState('MEDIUM');
  const [roundDuration] = useState('60');

  const loadData = useCallback(async () => {
    const [cRes, dRes] = await Promise.all([
      fetch('/api/v1/admin/companies/?pageSize=50', { credentials: 'include' }),
      fetch('/api/v1/admin/drives/', { credentials: 'include' }),
    ]);
    if (cRes.ok) setCompanies((await cRes.json()).companies || []);
    if (dRes.ok) setDrives((await dRes.json()).drives || []);
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const loadDriveDetail = async (id: string) => {
    const res = await fetch(`/api/v1/admin/drives/${id}/`, { credentials: 'include' });
    if (res.ok) {
      setActiveDrive((await res.json()).drive);
    }
  };

  const apiCall = async (url: string, method: string, body?: unknown) => {
    const res = await fetch(url, {
      method,
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      onFeedback(data.error || 'Action failed');
      return null;
    }
    return data;
  };

  const handleCreateDrive = async (e: React.FormEvent) => {
    e.preventDefault();
    const data = await apiCall('/api/v1/admin/drives/', 'POST', {
      companyId,
      recruitmentCycleId: cycleId,
      driveTitle,
    });
    if (data?.id) {
      setDriveTitle('');
      onFeedback('Campus Drive created. Configure Job Roles and Selection Rounds below.');
      await loadData();
      await loadDriveDetail(data.id);
    }
  };

  const handleAddRole = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeDrive) return;
    const years = gradYearsText
      .split(',')
      .map((s) => Number(s.trim()))
      .filter((n) => !Number.isNaN(n) && n > 2000);
    const data = await apiCall(`/api/v1/admin/drives/${activeDrive.id}/roles/`, 'POST', {
      title: roleTitle,
      roleType,
      totalCtc: roleType === 'INTERNSHIP' ? null : totalCtc || null,
      baseSalary: roleType === 'INTERNSHIP' ? null : baseSalary || null,
      monthlyStipend: roleType === 'INTERNSHIP' ? monthlyStipend || null : null,
      jobLocation,
      eligibleProgrammeIds: selectedProgIds,
      eligibleGraduationYears: years,
    });
    if (data) {
      setRoleTitle('');
      setTotalCtc('');
      setBaseSalary('');
      setMonthlyStipend('');
      setJobLocation('');
      setSelectedProgIds([]);
      setGradYearsText('');
      onFeedback('Job Role added.');
      await loadDriveDetail(activeDrive.id);
      await loadData();
    }
  };

  const handleAddRound = async (roleId: string) => {
    if (!roundName.trim() || !activeDrive) return;
    const data = await apiCall(`/api/v1/admin/roles/${roleId}/rounds/`, 'POST', {
      name: roundName,
      roundType,
      difficulty: roundDifficulty,
      durationMinutes: roundDuration ? Number(roundDuration) : null,
    });
    if (data) {
      setRoundName('');
      onFeedback('Selection Round added.');
      await loadDriveDetail(activeDrive.id);
    }
  };

  if (activeDrive) {
    return (
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
          <div className="flex items-center gap-3">
            <Button size="sm" variant="secondary" leftIcon={<ArrowLeft className="w-3.5 h-3.5" />} onClick={() => setActiveDrive(null)}>
              All Drives
            </Button>
            <div>
              <h1 className="text-lg font-bold text-navy-800">
                {activeDrive.companyName} — Cycle {activeDrive.recruitmentYear} {activeDrive.driveTitle && `(${activeDrive.driveTitle})`}
              </h1>
              <div className="flex items-center gap-2 mt-0.5">
                <Badge variant="neutral" size="sm">{activeDrive.lifecycleStatus}</Badge>
                <Badge variant={activeDrive.status === 'APPROVED' ? 'success' : 'warning'} size="sm">{activeDrive.status}</Badge>
              </div>
            </div>
          </div>

          <div className="flex gap-2">
            {activeDrive.status !== 'APPROVED' && (
              <Button
                size="sm"
                variant="primary"
                leftIcon={<CheckCircle2 className="w-3.5 h-3.5" />}
                onClick={async () => {
                  const res = await apiCall(`/api/v1/admin/drives/${activeDrive.id}/`, 'PATCH', { status: 'APPROVED' });
                  if (res?.drive) {
                    setActiveDrive(res.drive);
                    onFeedback('Campus Drive published.');
                    await loadData();
                  }
                }}
              >
                Publish Drive
              </Button>
            )}
          </div>
        </div>

        {/* Add Job Role Form */}
        <form onSubmit={handleAddRole} className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
          <h2 className="text-sm font-bold text-navy-800 flex items-center gap-2">
            <Briefcase className="w-4 h-4 text-brand-600" />
            <span>Add Job Role &amp; Eligibility</span>
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <input className="cp-input" placeholder="Role Name (e.g. SDE-1)" value={roleTitle} onChange={(e) => setRoleTitle(e.target.value)} required />
            <select className="cp-select" value={roleType} onChange={(e) => setRoleType(e.target.value as any)}>
              <option value="FULL_TIME">Full-Time</option>
              <option value="INTERNSHIP">Internship</option>
              <option value="PPO">PPO</option>
            </select>
            <input className="cp-input" placeholder="Job Location (e.g. Bengaluru)" value={jobLocation} onChange={(e) => setJobLocation(e.target.value)} />

            {roleType === 'INTERNSHIP' ? (
              <input className="cp-input" type="number" placeholder="Monthly Stipend (INR/month)" value={monthlyStipend} onChange={(e) => setMonthlyStipend(e.target.value)} />
            ) : (
              <>
                <input className="cp-input" type="number" placeholder="Total Annual CTC (INR)" value={totalCtc} onChange={(e) => setTotalCtc(e.target.value)} />
                <input className="cp-input" type="number" placeholder="Annual Base Salary (INR)" value={baseSalary} onChange={(e) => setBaseSalary(e.target.value)} />
              </>
            )}

            {roleType !== 'FULL_TIME' && (
              <input className="cp-input" placeholder="Eligible Grad Years (e.g. 2027, 2028)" value={gradYearsText} onChange={(e) => setGradYearsText(e.target.value)} />
            )}
          </div>

          <div className="text-xs space-y-1.5">
            <div className="font-semibold text-slate-700">Eligible Academic Programmes:</div>
            <div className="flex flex-wrap gap-2">
              {programmes.map((p) => (
                <label key={p.id} className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded border border-slate-200 bg-slate-50 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedProgIds.includes(p.id)}
                    onChange={(e) =>
                      setSelectedProgIds((prev) =>
                        e.target.checked ? [...prev, p.id] : prev.filter((id) => id !== p.id)
                      )
                    }
                  />
                  <span>{p.name} ({p.code})</span>
                </label>
              ))}
            </div>
          </div>

          <Button type="submit" size="sm" variant="primary" leftIcon={<Plus className="w-3.5 h-3.5" />}>
            Add Job Role
          </Button>
        </form>

        {/* Job Roles & Selection Rounds */}
        <div className="space-y-4">
          {(activeDrive.jobRoles || []).map((jr: any) => (
            <div key={jr.id} className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h3 className="text-sm font-bold text-navy-800">{jr.title} ({jr.roleType})</h3>
                  <p className="text-xs text-slate-500">
                    Programmes: {jr.eligibleProgrammeCodes.length > 0 ? jr.eligibleProgrammeCodes.join(', ') : 'None configured'}
                    {jr.roleType === 'INTERNSHIP' && jr.monthlyStipend ? ` • Stipend: ₹${jr.monthlyStipend}/mo` : ''}
                    {jr.roleType !== 'INTERNSHIP' && jr.totalCtc ? ` • CTC: ₹${jr.totalCtc}/yr` : ''}
                  </p>
                </div>
                <Button
                  size="sm"
                  variant="danger"
                  leftIcon={<Trash2 className="w-3 h-3" />}
                  onClick={async () => {
                    if (await apiCall(`/api/v1/admin/roles/${jr.id}/`, 'DELETE')) {
                      await loadDriveDetail(activeDrive.id);
                    }
                  }}
                >
                  Remove Role
                </Button>
              </div>

              {/* Selection Rounds */}
              <div className="space-y-2">
                <div className="text-xs font-bold text-slate-700">Selection Process ({jr.rounds?.length || 0} Rounds)</div>
                {(jr.rounds || []).map((r: any, idx: number) => (
                  <div key={r.id} className="flex items-center justify-between gap-2 p-2.5 rounded bg-slate-50 border border-slate-200 text-xs">
                    <div>
                      <span className="font-bold text-navy-800">Round {r.roundNumber}:</span> {r.name}{' '}
                      <span className="text-slate-500">({r.roundType} • {r.difficulty}{r.durationMinutes ? ` • ${r.durationMinutes}m` : ''})</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <Button size="sm" variant="secondary" disabled={idx === 0} onClick={async () => { await apiCall(`/api/v1/admin/rounds/${r.id}/`, 'PATCH', { direction: 'UP' }); await loadDriveDetail(activeDrive.id); }}>
                        <ArrowUp className="w-3 h-3" />
                      </Button>
                      <Button size="sm" variant="secondary" disabled={idx === jr.rounds.length - 1} onClick={async () => { await apiCall(`/api/v1/admin/rounds/${r.id}/`, 'PATCH', { direction: 'DOWN' }); await loadDriveDetail(activeDrive.id); }}>
                        <ArrowDown className="w-3 h-3" />
                      </Button>
                      <Button size="sm" variant="danger" onClick={async () => { if (await apiCall(`/api/v1/admin/rounds/${r.id}/`, 'DELETE')) await loadDriveDetail(activeDrive.id); }}>
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  </div>
                ))}

                <div className="grid grid-cols-1 sm:grid-cols-5 gap-2 pt-2">
                  <input className="cp-input text-xs sm:col-span-2" placeholder="Round Name (e.g. OA)" value={roundName} onChange={(e) => setRoundName(e.target.value)} />
                  <select className="cp-select text-xs" value={roundType} onChange={(e) => setRoundType(e.target.value)}>
                    <option value="ONLINE_ASSESSMENT">Online Assessment</option>
                    <option value="CODING_TEST">Coding Test</option>
                    <option value="TECHNICAL_INTERVIEW">Technical Interview</option>
                    <option value="HR_INTERVIEW">HR Interview</option>
                  </select>
                  <select className="cp-select text-xs" value={roundDifficulty} onChange={(e) => setRoundDifficulty(e.target.value)}>
                    <option value="EASY">Easy</option>
                    <option value="MEDIUM">Medium</option>
                    <option value="HARD">Hard</option>
                  </select>
                  <Button size="sm" variant="secondary" leftIcon={<Plus className="w-3.5 h-3.5" />} onClick={() => handleAddRound(jr.id)}>
                    Add Round
                  </Button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  const filteredDrives = drives.filter((d) =>
    !search.trim() || d.companyName.toLowerCase().includes(search.toLowerCase()) || String(d.recruitmentYear).includes(search)
  );

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-bold text-navy-800">Campus Drives &amp; Recruitment</h1>

      {companies.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-lg p-6 text-xs text-slate-600 flex items-center justify-between">
          <span>No companies exist yet. Create a company first before creating a Campus Drive.</span>
          <Button size="sm" variant="primary" onClick={onGoToCompanies}>Create Company</Button>
        </div>
      ) : (
        <form onSubmit={handleCreateDrive} className="bg-white border border-slate-200 rounded-lg p-4 grid grid-cols-1 sm:grid-cols-4 gap-2">
          <select className="cp-select text-xs" value={companyId} onChange={(e) => setCompanyId(e.target.value)} required>
            <option value="">Select Company</option>
            {companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select className="cp-select text-xs" value={cycleId} onChange={(e) => setCycleId(e.target.value)} required>
            <option value="">Select Recruitment Cycle</option>
            {cycles.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
          </select>
          <input className="cp-input text-xs" placeholder="Drive Title (optional)" value={driveTitle} onChange={(e) => setDriveTitle(e.target.value)} />
          <Button type="submit" variant="primary" size="sm" disabled={!companyId || !cycleId} leftIcon={<Plus className="w-3.5 h-3.5" />}>
            Create Drive
          </Button>
        </form>
      )}

      <input className="cp-input text-xs max-w-sm" placeholder="Filter drives by company or year..." value={search} onChange={(e) => setSearch(e.target.value)} />

      <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-100">
        {filteredDrives.map((d) => (
          <div key={d.id} className="p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div>
              <div className="font-bold text-slate-900">{d.companyName} • Cycle {d.recruitmentYear} {d.driveTitle && `(${d.driveTitle})`}</div>
              <div className="text-slate-500 mt-0.5">{d.jobRoles?.length || 0} Job Roles • {d.lifecycleStatus} • {d.status}</div>
            </div>
            <Button size="sm" variant="secondary" leftIcon={<Layers className="w-3.5 h-3.5" />} onClick={() => loadDriveDetail(d.id)}>
              Manage Drive
            </Button>
          </div>
        ))}
        {filteredDrives.length === 0 && (
          <p className="p-6 text-center text-xs text-slate-500">No Campus Drives found.</p>
        )}
      </div>
    </div>
  );
};
