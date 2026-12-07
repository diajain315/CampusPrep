import { expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import { LoginPage } from '@/routes/LoginPage';
import { AppLayout } from '@/components/layout/AppLayout';

function Workspace() {
  const {role, logout} = useAuth();
  return <button onClick={logout}>{role}</button>;
}

it('exchanges the popup credential, uses the rotated CSRF token and clears the user on logout', async () => {
  let callback: (result: {credential: string}) => void;
  vi.stubEnv('VITE_GOOGLE_CLIENT_ID', 'test-client');
  vi.stubGlobal('google', {accounts: {id: {
    initialize: (options: {callback: typeof callback}) => { callback = options.callback; },
    renderButton: (parent: HTMLElement) => {
      const button = document.createElement('button');
      button.textContent = 'Google';
      button.onclick = () => callback({credential: 'signed-credential'});
      parent.appendChild(button);
    },
  }}});
  const api = vi.fn()
    .mockResolvedValueOnce(Response.json({user: null, csrfToken: 'initial'}))
    .mockResolvedValueOnce(Response.json({user: {id: '1', role: 'VERIFIED_CONTRIBUTOR'}, csrfToken: 'rotated'}))
    .mockResolvedValueOnce(Response.json({user: null, csrfToken: 'next'}));
  vi.stubGlobal('fetch', api);
  render(<MemoryRouter initialEntries={['/login']}><AuthProvider><Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route path="/" element={<Workspace />} />
  </Routes></AuthProvider></MemoryRouter>);
  fireEvent.click(await screen.findByRole('button', {name: 'Google'}));
  fireEvent.click(await screen.findByRole('button', {name: 'VERIFIED_CONTRIBUTOR'}));
  expect(await screen.findByRole('button', {name: 'PUBLIC_VISITOR'})).toBeInTheDocument();
  expect(api).toHaveBeenCalledWith('/api/v1/auth/google/', expect.objectContaining({
    body: JSON.stringify({credential: 'signed-credential'}),
    headers: expect.objectContaining({'X-CSRFToken': 'initial'}),
  }));
  expect(api).toHaveBeenCalledWith('/api/v1/auth/logout/', expect.objectContaining({
    headers: expect.objectContaining({'X-CSRFToken': 'rotated'}),
  }));
});

it('redirects unauthenticated visitors from portal routes to the login page', async () => {
  vi.stubEnv('VITE_GOOGLE_CLIENT_ID', '');
  vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(Response.json({user: null, csrfToken: 'initial'})));
  render(
    <MemoryRouter initialEntries={['/']}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<AppLayout />}>
            <Route index element={<div>Home Content</div>} />
          </Route>
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  );
  expect(await screen.findByRole('heading', { name: 'Sign In to CampusPrep' })).toBeInTheDocument();
  expect(screen.queryByText('Home Content')).not.toBeInTheDocument();
});

it('supports signing in with @dau.ac.in email and password and redirects to Home', async () => {
  vi.stubEnv('VITE_GOOGLE_CLIENT_ID', '');
  const api = vi.fn()
    .mockResolvedValueOnce(Response.json({user: null, csrfToken: 'initial'}))
    .mockResolvedValueOnce(Response.json({user: {id: '2', role: 'VERIFIED_CONTRIBUTOR'}, csrfToken: 'logged-in'}));
  vi.stubGlobal('fetch', api);
  render(
    <MemoryRouter initialEntries={['/login']}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<Workspace />} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  );
  fireEvent.change(await screen.findByLabelText('DAU Email'), { target: { value: '202301001@dau.ac.in' } });
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'StrongPass123!' } });
  fireEvent.click(screen.getByRole('button', { name: 'Sign In' }));
  expect(await screen.findByRole('button', { name: 'VERIFIED_CONTRIBUTOR' })).toBeInTheDocument();
  expect(api).toHaveBeenCalledWith('/api/v1/auth/login/', expect.objectContaining({
    body: JSON.stringify({ email: '202301001@dau.ac.in', password: 'StrongPass123!' }),
    headers: expect.objectContaining({ 'X-CSRFToken': 'initial' }),
  }));
});

it('redirects to Sign In after registering and then navigates to Home on sign in', async () => {
  vi.stubEnv('VITE_GOOGLE_CLIENT_ID', '');
  const api = vi.fn()
    .mockResolvedValueOnce(Response.json({user: null, csrfToken: 'initial'}))
    .mockResolvedValueOnce(Response.json({user: null, csrfToken: 'after-reg'}, { status: 201 }))
    .mockResolvedValueOnce(Response.json({user: {id: '3', role: 'VERIFIED_CONTRIBUTOR'}, csrfToken: 'signed-in'}));
  vi.stubGlobal('fetch', api);
  render(
    <MemoryRouter initialEntries={['/login?mode=register']}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<Workspace />} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  );
  fireEvent.change(await screen.findByLabelText('DAU Email'), { target: { value: '202301222@dau.ac.in' } });
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'StrongPass123!' } });
  fireEvent.click(screen.getByRole('button', { name: 'Register' }));

  expect(await screen.findByText(/Account registered! Please sign in/i)).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'Sign In to CampusPrep' })).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'StrongPass123!' } });
  fireEvent.click(screen.getByRole('button', { name: 'Sign In' }));
  expect(await screen.findByRole('button', { name: 'VERIFIED_CONTRIBUTOR' })).toBeInTheDocument();
});
