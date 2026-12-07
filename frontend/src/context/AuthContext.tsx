import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { CurrentUser, UserRole } from '@/types';

import { scopeFixtureData } from '@/lib/api/adapter';

interface AuthState {
  currentUser: CurrentUser | null;
  role: UserRole;
  login: (credential: string) => Promise<void>;
  loginWithPassword: (email: string, password: string) => Promise<void>;
  registerWithPassword: (payload: {
    email: string;
    password: string;
    firstName?: string;
    lastName?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthState | undefined>(undefined);
export const AuthProvider: React.FC<{children: React.ReactNode}> = ({ children }) => {
  const [currentUser, setUser] = useState<CurrentUser | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState('');
  const csrf = useRef('');
  const sync = useCallback(async (path: string, body?: object) => {
    const response = await fetch('/api/v1/auth/' + path + '/', {
      method: body ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store',
      headers: body ? {'Content-Type': 'application/json', 'X-CSRFToken': csrf.current} : {},
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) {
      const data = await response.json().catch(() => null);
      throw new Error(data?.error || 'CampusPrep could not authenticate this session.');
    }
    const result = await response.json();
    csrf.current = result.csrfToken;
    scopeFixtureData(result.user?.id);
    setUser(result.user);
    setError('');
  }, []);
  const restoring = useRef<Promise<void> | null>(null);
  const lastSyncAt = useRef(0);
  useEffect(() => {
    restoring.current ??= sync('me').then(() => {
      lastSyncAt.current = Date.now();
    });
    restoring.current.catch(() => setError('Session unavailable. Refresh to retry.')).finally(() => setReady(true));
  }, [sync]);

  useEffect(() => {
    const onFocus = () => {
      if (Date.now() - lastSyncAt.current < 2000) return;
      lastSyncAt.current = Date.now();
      sync('me').catch(() => {});
    };
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, [sync]);
  const login = useCallback(async (credential: string) => {
    if (!csrf.current) await sync('me');
    await sync('google', {credential});
  }, [sync]);
  const loginWithPassword = useCallback(async (email: string, password: string) => {
    if (!csrf.current) await sync('me');
    await sync('login', {email, password});
  }, [sync]);
  const registerWithPassword = useCallback(async (payload: {
    email: string;
    password: string;
    firstName?: string;
    lastName?: string;
  }) => {
    if (!csrf.current) await sync('me');
    await sync('register', payload);
  }, [sync]);
  const logout = async () => {
    try { await sync('logout', {}); }
    catch { setError('Sign-out failed. Refresh and try again.'); }
  };
  return <AuthContext.Provider value={{currentUser, role: currentUser?.role ?? 'PUBLIC_VISITOR', login, loginWithPassword, registerWithPassword, logout}}>
    {error && <p role="alert">{error}</p>}
    {ready ? <React.Fragment key={currentUser?.id ?? 'public'}>{children}</React.Fragment> : <p>Checking session…</p>}
  </AuthContext.Provider>;
};

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error('Missing AuthProvider');
  return value;
}
