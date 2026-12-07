import React, { useEffect, useRef, useState } from 'react';
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { BrandLogo } from '@/components/ui/BrandLogo';
import { Button } from '@/components/ui/Button';

interface GoogleIdentity {
  initialize(options: {client_id: string; ux_mode: 'popup'; hd: string; callback: (r: {credential: string}) => void}): void;
  renderButton(parent: HTMLElement, options: {theme: string; size: string}): void;
}
declare global { interface Window { google?: {accounts: {id: GoogleIdentity}} } }

export function LoginPage() {
  const { login, loginWithPassword, registerWithPassword, currentUser } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const button = useRef<HTMLDivElement>(null);

  const [mode, setMode] = useState<'signin' | 'register'>(
    searchParams.get('mode') === 'register' ? 'register' : 'signin'
  );
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [googleNotice, setGoogleNotice] = useState('');

  const from = (location.state as { from?: string } | null)?.from || '/';
  const redirectTarget = from === '/login' || from === '/register' ? '/' : from;

  useEffect(() => {
    setMode(searchParams.get('mode') === 'register' ? 'register' : 'signin');
  }, [searchParams]);

  useEffect(() => {
    if (currentUser) return;
    const render = () => {
      const id = window.google?.accounts.id;
      if (!id || !button.current || !import.meta.env.VITE_GOOGLE_CLIENT_ID) {
        setGoogleNotice('Google Sign-In is currently unavailable.');
        return;
      }
      setGoogleNotice('');
      button.current.innerHTML = '';
      id.initialize({
        client_id: import.meta.env.VITE_GOOGLE_CLIENT_ID,
        ux_mode: 'popup',
        hd: 'dau.ac.in',
        callback: ({ credential }) => {
          setError('');
          login(credential).catch((err) =>
            setError(
              err instanceof Error && err.message
                ? err.message
                : 'Sign-in failed. Use your verified @dau.ac.in Google account and try again.'
            )
          );
        },
      });
      id.renderButton(button.current, { theme: 'outline', size: 'large' });
    };
    if (window.google?.accounts.id) {
      render();
      return;
    }
    const script = document.createElement('script');
    script.src = 'https://accounts.google.com/gsi/client';
    script.async = true;
    script.onload = render;
    script.onerror = () => setGoogleNotice('Google Sign-In could not load right now.');
    document.head.appendChild(script);
    return () => {
      script.onload = null;
      script.onerror = null;
      script.remove();
    };
  }, [login, currentUser]);

  if (currentUser) return <Navigate to={redirectTarget} replace />;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');
    setSubmitting(true);
    try {
      if (mode === 'register') {
        await registerWithPassword({
          email: email.trim(),
          password,
          firstName: firstName.trim(),
          lastName: lastName.trim(),
        });
        setPassword('');
        setFirstName('');
        setLastName('');
        setMode('signin');
        setSuccessMsg('Account registered! Please sign in with your @dau.ac.in email and password.');
        navigate('/login', { replace: true, state: location.state });
      } else {
        await loginWithPassword(email.trim(), password);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const switchMode = (next: 'signin' | 'register') => {
    setMode(next);
    setError('');
    setSuccessMsg('');
  };

  return (
    <div className="min-h-screen w-full grid grid-cols-1 lg:grid-cols-12 bg-white">
      {/* Left Half: Full-height campus photo, Logo & balanced editorial intro */}
      <div className="lg:col-span-6 relative min-h-[260px] lg:min-h-screen bg-navy-950 flex flex-col justify-between p-6 sm:p-10 lg:p-14 text-white">
        <img
          src="/images/hero-campus.jpg"
          alt="Dhirubhai Ambani University campus"
          className="absolute inset-0 w-full h-full object-cover"
        />
        <div
          aria-hidden="true"
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(160deg, rgba(6, 18, 30, 0.72) 0%, rgba(10, 28, 46, 0.80) 50%, rgba(6, 18, 30, 0.92) 100%)',
          }}
        />

        <div className="relative flex items-center gap-3">
          <div className="w-11 h-11 rounded-lg bg-white p-1.5 flex items-center justify-center shadow-sm shrink-0">
            <BrandLogo className="w-full h-full" />
          </div>
          <div>
            <div className="text-base font-bold tracking-tight text-white">CampusPrep</div>
            <div className="text-[11px] font-medium text-emerald-300">
              Dhirubhai Ambani University
            </div>
          </div>
        </div>

        <div className="relative my-auto py-8 lg:py-12 max-w-md space-y-5">
          <span className="inline-block text-[11px] font-semibold uppercase tracking-wider text-emerald-300 bg-white/10 border border-white/15 px-2.5 py-1 rounded-md backdrop-blur-sm">
            Verified Campus Portal
          </span>
          <div className="space-y-2.5">
            <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold leading-tight text-white">
              DAU Placement Intelligence
            </h1>
            <p className="text-xs sm:text-sm text-slate-200 leading-relaxed">
              Verified company drives, hiring rounds, and peer interview notes in one workspace.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5 pt-1 text-xs font-medium text-emerald-200/95">
            <span>Hiring Drives</span>
            <span aria-hidden="true" className="text-white/35">|</span>
            <span>Round Logs</span>
            <span aria-hidden="true" className="text-white/35">|</span>
            <span>Private Pseudonyms</span>
          </div>
        </div>

        <div className="relative text-[11px] text-slate-300 border-t border-white/15 pt-4 hidden lg:block">
          Restricted to active <span className="text-white font-medium">@dau.ac.in</span> student &amp; alumni accounts.
        </div>
      </div>

      {/* Right Half: Sign In / Register Form + Google Sign-In */}
      <div className="lg:col-span-6 flex flex-col justify-center px-6 sm:px-12 lg:px-16 py-10 bg-white">
        <div className="w-full max-w-md mx-auto space-y-6">
          {/* Mode Tabs */}
          <div className="space-y-4">
            <div role="tablist" aria-label="Authentication mode" className="grid grid-cols-2 rounded-lg bg-slate-100 p-1">
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'signin'}
                onClick={() => switchMode('signin')}
                className={`py-2 text-xs sm:text-sm font-semibold rounded-md transition-colors ${
                  mode === 'signin'
                    ? 'bg-white text-navy-800 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'register'}
                onClick={() => switchMode('register')}
                className={`py-2 text-xs sm:text-sm font-semibold rounded-md transition-colors ${
                  mode === 'register'
                    ? 'bg-white text-navy-800 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Register
              </button>
            </div>

            <div>
              <h2 className="text-xl sm:text-2xl font-bold text-navy-800 tracking-tight">
                {mode === 'signin' ? 'Sign In to CampusPrep' : 'Create DAU Account'}
              </h2>
              <p className="text-xs text-slate-500 mt-1">
                {mode === 'signin'
                  ? 'Use your @dau.ac.in account to continue.'
                  : 'Register with your @dau.ac.in institutional email.'}
              </p>
            </div>
          </div>

          {successMsg && (
            <div
              role="status"
              className="text-xs text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-3.5 py-2.5"
            >
              {successMsg}
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2"
            >
              <span>{error}</span>
              {mode === 'signin' && error.toLowerCase().includes('register first') && (
                <button
                  type="button"
                  onClick={() => switchMode('register')}
                  className="font-semibold text-rose-800 underline hover:text-rose-950"
                >
                  Register now →
                </button>
              )}
            </div>
          )}

          {/* Email & Password Form */}
          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === 'register' && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    First Name
                  </label>
                  <input
                    type="text"
                    value={firstName}
                    onChange={(e) => setFirstName(e.target.value)}
                    placeholder="First name"
                    className="cp-input text-xs sm:text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Last Name
                  </label>
                  <input
                    type="text"
                    value={lastName}
                    onChange={(e) => setLastName(e.target.value)}
                    placeholder="Last name"
                    className="cp-input text-xs sm:text-sm"
                  />
                </div>
              </div>
            )}

            <div>
              <label htmlFor="auth-email" className="block text-xs font-semibold text-slate-700 mb-1">
                DAU Email
              </label>
              <input
                id="auth-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="202301001@dau.ac.in"
                className="cp-input text-xs sm:text-sm"
              />
            </div>

            <div>
              <label htmlFor="auth-password" className="block text-xs font-semibold text-slate-700 mb-1">
                Password
              </label>
              <input
                id="auth-password"
                type="password"
                required
                minLength={8}
                autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={mode === 'register' ? 'Minimum 8 characters' : 'Enter your password'}
                className="cp-input text-xs sm:text-sm"
              />
            </div>

            <Button
              type="submit"
              variant="primary"
              disabled={submitting}
              className="w-full"
              rightIcon={<ArrowRight className="w-4 h-4" />}
            >
              {submitting
                ? mode === 'register'
                  ? 'Creating account...'
                  : 'Signing in...'
                : mode === 'register'
                  ? 'Register'
                  : 'Sign In'}
            </Button>
          </form>

          {/* Google Workspace Sign-In */}
          <div className="relative">
            <div className="absolute inset-0 flex items-center" aria-hidden="true">
              <div className="w-full border-t border-slate-200" />
            </div>
            <div className="relative flex justify-center text-[11px] uppercase tracking-wider">
              <span className="bg-white px-3 text-slate-400 font-medium">or continue with</span>
            </div>
          </div>

          <div className="space-y-2">
            <div ref={button} className="min-h-[42px] flex justify-center" />
            {googleNotice && (
              <p className="text-[11px] text-center text-slate-400">{googleNotice}</p>
            )}
          </div>

          <div className="pt-4 border-t border-slate-200 flex items-center justify-between text-xs text-slate-500">
            <span>Placement Cell Admin?</span>
            <Link
              to="/admin/login"
              className="font-semibold text-brand-700 hover:text-brand-800 underline"
            >
              Admin Portal →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
