import React, { useState, useEffect, useCallback } from 'react';
import { Building2, Plus, Search, Pencil, Trash2, ExternalLink, CheckCircle2 } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';

interface Props {
  onFeedback: (msg: string) => void;
  onChanged: () => void;
}

const getCsrfToken = (): string => {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
};

export const CompanyManagementSection: React.FC<Props> = ({ onFeedback, onChanged }) => {
  const [companies, setCompanies] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [q, setQ] = useState('');
  const [verified, setVerified] = useState('ALL');

  const [editingId, setEditingId] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [industry, setIndustry] = useState('');
  const [website, setWebsite] = useState('');
  const [logoUrl, setLogoUrl] = useState('');
  const [headquarters, setHeadquarters] = useState('');
  const [overview, setOverview] = useState('');
  const [isVerified, setIsVerified] = useState(true);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  const loadCompanies = useCallback(async () => {
    const params = new URLSearchParams({ page: String(page), pageSize: '15' });
    if (q.trim()) params.set('q', q.trim());
    if (verified !== 'ALL') params.set('verified', verified);
    const res = await fetch(`/api/v1/admin/companies/?${params.toString()}`, { credentials: 'include' });
    if (res.ok) {
      const data = await res.json();
      setCompanies(data.companies || []);
      setTotal(data.total || 0);
      setTotalPages(data.totalPages || 1);
    }
  }, [page, q, verified]);

  useEffect(() => {
    loadCompanies();
  }, [loadCompanies]);

  const resetForm = () => {
    setEditingId(null);
    setName('');
    setSlug('');
    setIndustry('');
    setWebsite('');
    setLogoUrl('');
    setHeadquarters('');
    setOverview('');
    setIsVerified(true);
    setFieldErrors({});
  };

  const startEdit = (c: any) => {
    setEditingId(c.id);
    setName(c.name || '');
    setSlug(c.slug || '');
    setIndustry(c.industry || '');
    setWebsite(c.website || '');
    setLogoUrl(c.logoUrl || '');
    setHeadquarters(c.headquarters || '');
    setOverview(c.overview || '');
    setIsVerified(Boolean(c.isVerified));
    setFieldErrors({});
    setShowForm(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFieldErrors({});
    const url = editingId ? `/api/v1/admin/companies/${editingId}/` : '/api/v1/admin/companies/';
    const method = editingId ? 'PATCH' : 'POST';
    try {
      const res = await fetch(url, {
        method,
        credentials: 'include',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        body: JSON.stringify({ name, slug, industry, website, logoUrl, headquarters, overview, isVerified }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setFieldErrors(data.errors || {});
        onFeedback(data.error || 'Failed to save company.');
        return;
      }
      onFeedback(editingId ? 'Company updated successfully.' : 'Company created successfully.');
      resetForm();
      setShowForm(false);
      await loadCompanies();
      onChanged();
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (c: any) => {
    if (!window.confirm(`Delete "${c.name}"? This cannot be undone.`)) return;
    const res = await fetch(`/api/v1/admin/companies/${c.id}/`, {
      method: 'DELETE',
      credentials: 'include',
      headers: { 'X-CSRFToken': getCsrfToken() },
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      onFeedback(data.error || 'Unable to delete company.');
      return;
    }
    onFeedback(`Deleted "${c.name}".`);
    await loadCompanies();
    onChanged();
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <h1 className="text-xl font-bold text-navy-800">Companies ({total})</h1>
        <Button
          size="sm"
          variant="primary"
          leftIcon={<Plus className="w-3.5 h-3.5" />}
          onClick={() => {
            resetForm();
            setShowForm(!showForm);
          }}
        >
          {showForm ? 'Close Form' : 'Create Company'}
        </Button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
          <h2 className="text-sm font-bold text-navy-800">
            {editingId ? 'Edit Company Profile' : 'Create Company Profile'}
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Company Name *</label>
              <input className="cp-input" value={name} onChange={(e) => setName(e.target.value)} required />
              {fieldErrors.name && <p className="text-rose-600 mt-1">{fieldErrors.name}</p>}
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Industry *</label>
              <input className="cp-input" value={industry} onChange={(e) => setIndustry(e.target.value)} required placeholder="e.g. Enterprise SaaS" />
              {fieldErrors.industry && <p className="text-rose-600 mt-1">{fieldErrors.industry}</p>}
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Official Website</label>
              <input className="cp-input" value={website} onChange={(e) => setWebsite(e.target.value)} placeholder="https://..." />
              {fieldErrors.website && <p className="text-rose-600 mt-1">{fieldErrors.website}</p>}
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Logo URL</label>
              <div className="flex items-center gap-2">
                <input className="cp-input flex-1" value={logoUrl} onChange={(e) => setLogoUrl(e.target.value)} placeholder="https://..." />
                {logoUrl ? (
                  <img src={logoUrl} alt="Logo preview" className="w-8 h-8 rounded border border-slate-200 object-contain bg-white" />
                ) : (
                  <div className="w-8 h-8 rounded border border-slate-200 bg-slate-50 flex items-center justify-center text-slate-400">
                    <Building2 className="w-4 h-4" />
                  </div>
                )}
              </div>
              {fieldErrors.logoUrl && <p className="text-rose-600 mt-1">{fieldErrors.logoUrl}</p>}
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Headquarters</label>
              <input className="cp-input" value={headquarters} onChange={(e) => setHeadquarters(e.target.value)} placeholder="e.g. Bengaluru, India" />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Slug (auto-generated if blank)</label>
              <input className="cp-input font-mono" value={slug} onChange={(e) => setSlug(e.target.value)} placeholder="auto-generated" />
            </div>
          </div>
          <div className="text-xs">
            <label className="block font-semibold text-slate-700 mb-1">Company Overview</label>
            <textarea className="cp-input min-h-[72px]" value={overview} onChange={(e) => setOverview(e.target.value)} />
          </div>
          <div className="flex items-center justify-between pt-2">
            <label className="inline-flex items-center gap-2 text-xs text-slate-700">
              <input type="checkbox" checked={isVerified} onChange={(e) => setIsVerified(e.target.checked)} />
              <span>Verified Company</span>
            </label>
            <Button type="submit" variant="primary" size="sm" isLoading={saving}>
              {editingId ? 'Save Changes' : 'Create Company'}
            </Button>
          </div>
        </form>
      )}

      {/* Search & Filter */}
      <div className="bg-white border border-slate-200 rounded-lg p-3 flex flex-col sm:flex-row gap-2">
        <div className="relative flex-1">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
          <input className="cp-input text-xs pl-8" placeholder="Search company name, industry, headquarters..." value={q} onChange={(e) => { setPage(1); setQ(e.target.value); }} />
        </div>
        <select className="cp-select text-xs sm:w-44" value={verified} onChange={(e) => { setPage(1); setVerified(e.target.value); }}>
          <option value="ALL">All Verification</option>
          <option value="VERIFIED">Verified Only</option>
          <option value="UNVERIFIED">Unverified Only</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="p-3 font-semibold">Company</th>
              <th className="p-3 font-semibold">Industry / HQ</th>
              <th className="p-3 font-semibold">Drives</th>
              <th className="p-3 font-semibold">Status</th>
              <th className="p-3 font-semibold text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {companies.map((c) => (
              <tr key={c.id} className="hover:bg-slate-50/70">
                <td className="p-3">
                  <div className="font-semibold text-slate-900 flex items-center gap-1.5">
                    <span>{c.name}</span>
                    {c.website && (
                      <a href={c.website} target="_blank" rel="noopener noreferrer" className="text-brand-600">
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                  <div className="text-[11px] text-slate-500 font-mono">{c.slug}</div>
                </td>
                <td className="p-3">
                  <div>{c.industry}</div>
                  <div className="text-[11px] text-slate-500">{c.headquarters || '—'}</div>
                </td>
                <td className="p-3 tabular-nums">{c.drivesCount}</td>
                <td className="p-3">
                  {c.isVerified ? (
                    <Badge variant="success" size="sm" icon={<CheckCircle2 className="w-3 h-3" />}>Verified</Badge>
                  ) : (
                    <Badge variant="neutral" size="sm">Unverified</Badge>
                  )}
                </td>
                <td className="p-3 text-right space-x-1.5">
                  <Button size="sm" variant="secondary" onClick={() => startEdit(c)} leftIcon={<Pencil className="w-3 h-3" />}>Edit</Button>
                  <Button size="sm" variant="danger" onClick={() => handleDelete(c)} leftIcon={<Trash2 className="w-3 h-3" />}>Delete</Button>
                </td>
              </tr>
            ))}
            {companies.length === 0 && (
              <tr><td colSpan={5} className="p-6 text-center text-slate-500">No companies found.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between text-xs text-slate-600">
        <span>Page {page} of {totalPages}</span>
        <div className="flex gap-2">
          <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</Button>
          <Button size="sm" variant="secondary" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</Button>
        </div>
      </div>
    </div>
  );
};
