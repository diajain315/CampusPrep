import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Lock, User as UserIcon, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { BrandLogo } from '@/components/ui/BrandLogo';

const getCsrfToken = (): string => {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
};

export const AdminLoginPage: React.FC = () => {
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch('/api/v1/admin/auth/me/', { credentials: 'include' })
      .then((r) => r.json())
      .then((data) => {
        if (data.admin) navigate('/admin', { replace: true });
      })
      .catch(() => {});
  }, [navigate]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/v1/admin/auth/login/', {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();
      if (!res.ok || !data.admin) {
        setError(data.error || 'Invalid administrator credentials');
        return;
      }
      navigate('/admin', { replace: true });
    } catch {
      setError('Unable to reach authentication server.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 sm:py-14">
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden grid grid-cols-1 md:grid-cols-12 shadow-sm">
        <div className="md:col-span-5 relative min-h-[190px] sm:min-h-[240px] bg-navy-950">
          <img
            src="/images/corporate-atrium.jpg"
            alt="Placement Cell Administration"
            className="absolute inset-0 w-full h-full object-cover"
          />
          <div
            aria-hidden="true"
            className="absolute inset-0"
            style={{
              background:
                'linear-gradient(180deg, rgba(6, 18, 30, 0.55) 0%, rgba(6, 18, 30, 0.92) 100%)',
            }}
          />
          <div className="relative h-full p-6 flex flex-col justify-end text-white space-y-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
              Placement Cell Console
            </span>
            <h2 className="text-lg font-bold leading-snug">
              Manage companies, campus drives, selection rounds, and moderation.
            </h2>
          </div>
        </div>

        <div className="md:col-span-7 p-6 sm:p-10 space-y-5">
          <div className="space-y-1.5">
            <BrandLogo className="w-12 h-12" />
            <h1 className="text-xl sm:text-2xl font-bold text-navy-800 tracking-tight">
              Placement Cell Administration
            </h1>
            <p className="text-xs text-slate-600">
              Authorized CampusPrep Administrators &amp; Super Administrators only.
            </p>
          </div>

          {error && (
            <div className="p-3 rounded-md bg-rose-50 border border-rose-200 text-xs text-rose-800 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="admin-username" className="block text-xs font-semibold text-slate-700 mb-1">
                Administrator Username
              </label>
              <div className="relative">
                <UserIcon className="absolute left-3 top-2.5 w-4 h-4 text-slate-400" />
                <input
                  id="admin-username"
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                  autoComplete="username"
                  className="cp-input pl-9"
                />
              </div>
            </div>

            <div>
              <label htmlFor="admin-password" className="block text-xs font-semibold text-slate-700 mb-1">
                Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 w-4 h-4 text-slate-400" />
                <input
                  id="admin-password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                  className="cp-input pl-9"
                />
              </div>
            </div>

            <Button type="submit" variant="primary" size="md" isLoading={loading} className="w-full">
              Sign In to Admin Console
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
};
