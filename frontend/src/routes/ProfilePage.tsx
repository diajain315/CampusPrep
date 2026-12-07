import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  User as UserIcon,
  ShieldCheck,
  Lock,
  CheckCircle2,
  AlertCircle,
  GraduationCap,
} from 'lucide-react';
import { Breadcrumbs } from '@/components/ui/Breadcrumbs';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';

interface BackendProfile {
  id: string;
  email: string;
  stablePseudonym: string;
  firstName: string;
  lastName: string;
  fullName: string;
  studentId: string | null;
  batchYear: number | null;
  affiliationLabel: string;
  role: string;
  is_verified_contributor: boolean;
  isAlumniQualified: boolean;
  isModerator: boolean;
  isAdministrator: boolean;
  nameUpdatedAt: string | null;
  canEditName: boolean;
}

const getCsrfToken = (): string => {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
};

export const ProfilePage: React.FC = () => {
  const [profile, setProfile] = useState<BackendProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  useEffect(() => {
    const loadProfile = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch('/api/v1/auth/profile/', {
          credentials: 'include',
        });
        if (res.status === 401) {
          setError('Please sign in with your @dau.ac.in Google account to view your profile.');
          return;
        }
        if (!res.ok) {
          setError('Unable to load your profile from the server.');
          return;
        }
        const data = await res.json();
        setProfile(data.user);
        setFirstName(data.user.firstName || '');
        setLastName(data.user.lastName || '');
      } catch {
        setError('Unable to reach the backend server.');
      } finally {
        setLoading(false);
      }
    };
    loadProfile();
  }, []);

  const handleNameSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile?.canEditName) return;
    setSaving(true);
    setSaveError(null);
    setSaveMessage(null);
    try {
      const res = await fetch('/api/v1/auth/profile/', {
        method: 'PATCH',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
        body: JSON.stringify({ firstName, lastName }),
      });
      const data = await res.json();
      if (!res.ok) {
        setSaveError(data.error || 'Failed to update name.');
        return;
      }
      setProfile(data.user);
      setFirstName(data.user.firstName);
      setLastName(data.user.lastName);
      setSaveMessage('Your name has been confirmed and locked.');
    } catch {
      setSaveError('Network error while updating your name.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <LoadingSpinner size="lg" label="Loading your DAU profile..." />
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-4">
        <Breadcrumbs items={[{ label: 'My Profile' }]} />
        <div className="bg-white border border-slate-200 rounded-lg p-6 space-y-3">
          <div className="flex items-center gap-2 text-navy-800 font-semibold text-sm">
            <AlertCircle className="w-4 h-4 text-amber-600" />
            <span>Authentication Required</span>
          </div>
          <p className="text-xs text-slate-600">{error}</p>
          <Link to="/login">
            <Button variant="primary" size="sm">
              Go to Sign In
            </Button>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <Breadcrumbs items={[{ label: 'My Profile' }]} />

      <div className="border-b border-slate-200 pb-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-800 tracking-tight flex items-center gap-2">
            <UserIcon className="w-5 h-5 text-brand-600" />
            <span>My Profile</span>
          </h1>
          <p className="text-xs text-slate-600 mt-1">
            Private Account Identity — visible only to you. Public contributions use your anonymous username unless you opt in per contribution.
          </p>
        </div>
        <Badge variant="brand">{profile.role.replace(/_/g, ' ')}</Badge>
      </div>

      {/* Identity & Institutional Details */}
      <section className="bg-white border border-slate-200 rounded-lg p-6 space-y-5">
        <h2 className="text-sm font-bold text-navy-800 uppercase tracking-wider">
          Institutional &amp; Account Identity
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div className="p-3 rounded-md bg-slate-50 border border-slate-200">
            <div className="text-slate-500">Full Name</div>
            <div className="text-sm font-semibold text-slate-900 mt-0.5">
              {profile.fullName || 'Not set'}
            </div>
          </div>

          <div className="p-3 rounded-md bg-slate-50 border border-slate-200">
            <div className="text-slate-500">Institutional Email</div>
            <div className="text-sm font-semibold text-slate-900 mt-0.5">{profile.email}</div>
          </div>

          <div className="p-3 rounded-md bg-slate-50 border border-slate-200">
            <div className="text-slate-500">Student ID</div>
            <div className="text-sm font-semibold text-slate-900 mt-0.5 tabular-nums">
              {profile.studentId || 'Non-student / Not applicable'}
            </div>
          </div>

          <div className="p-3 rounded-md bg-slate-50 border border-slate-200">
            <div className="text-slate-500">Joining Batch</div>
            <div className="text-sm font-semibold text-slate-900 mt-0.5 tabular-nums">
              {profile.batchYear ?? 'Not applicable'}
            </div>
          </div>

          <div className="p-3 rounded-md bg-slate-50 border border-slate-200">
            <div className="text-slate-500">DAU Affiliation</div>
            <div className="text-sm font-semibold text-slate-900 mt-0.5 flex items-center gap-1.5">
              <GraduationCap className="w-4 h-4 text-brand-600" />
              <span>{profile.affiliationLabel}</span>
            </div>
          </div>

          <div className="p-3 rounded-md bg-slate-50 border border-slate-200">
            <div className="text-slate-500">Anonymous Username (Public Handle)</div>
            <div className="text-sm font-mono font-semibold text-navy-800 mt-0.5">
              {profile.stablePseudonym}
            </div>
          </div>
        </div>

        <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-500 mr-1">Contributor Badges:</span>
          {profile.is_verified_contributor && (
            <Badge variant="success" size="sm" icon={<ShieldCheck className="w-3 h-3" />}>
              Verified Contributor
            </Badge>
          )}
          {profile.isAlumniQualified && (
            <Badge variant="brand" size="sm">
              Alumni Contributor
            </Badge>
          )}
          {profile.isModerator && (
            <Badge variant="warning" size="sm">
              Moderator
            </Badge>
          )}
          {profile.isAdministrator && (
            <Badge variant="danger" size="sm">
              Administrator
            </Badge>
          )}
        </div>
      </section>

      {/* One-Time Name Correction */}
      <section className="bg-white border border-slate-200 rounded-lg p-6 space-y-4">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-sm font-bold text-navy-800 uppercase tracking-wider">
            Name Confirmation &amp; One-Time Correction
          </h2>
          {!profile.canEditName && (
            <Badge variant="neutral" size="sm" icon={<Lock className="w-3 h-3" />}>
              Locked
            </Badge>
          )}
        </div>

        {saveMessage && (
          <div className="p-3 rounded-md bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{saveMessage}</span>
          </div>
        )}

        {saveError && (
          <div className="p-3 rounded-md bg-rose-50 border border-rose-200 text-xs text-rose-800 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{saveError}</span>
          </div>
        )}

        {profile.canEditName ? (
          <form onSubmit={handleNameSubmit} className="space-y-4">
            <p className="text-xs text-slate-600">
              You may correct your first and last name together <strong>exactly once</strong>. Once saved, self-service editing is permanently locked.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="profile-first-name" className="block text-xs font-semibold text-slate-700 mb-1">
                  First Name
                </label>
                <input
                  id="profile-first-name"
                  type="text"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  required
                  maxLength={150}
                  className="cp-input"
                />
              </div>
              <div>
                <label htmlFor="profile-last-name" className="block text-xs font-semibold text-slate-700 mb-1">
                  Last Name
                </label>
                <input
                  id="profile-last-name"
                  type="text"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  required
                  maxLength={150}
                  className="cp-input"
                />
              </div>
            </div>
            <Button type="submit" variant="primary" size="sm" isLoading={saving}>
              Save &amp; Lock Name
            </Button>
          </form>
        ) : (
          <div className="p-4 rounded-md bg-slate-50 border border-slate-200 text-xs text-slate-600 space-y-1">
            <p className="font-semibold text-slate-800">
              Self-service name editing is locked.
            </p>
            <p>
              Your name was confirmed on{' '}
              <span className="font-medium text-slate-800">
                {profile.nameUpdatedAt ? new Date(profile.nameUpdatedAt).toLocaleDateString() : 'record'}
              </span>
              . If you need a further correction, please contact a CampusPrep Administrator.
            </p>
          </div>
        )}
      </section>
    </div>
  );
};
