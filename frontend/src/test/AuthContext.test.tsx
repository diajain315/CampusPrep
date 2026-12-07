import { expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AuthProvider, useAuth } from '@/context/AuthContext';

function Status() { return <span>{useAuth().role}</span>; }

it('restores server identity even when a different demo role is stored', async () => {
  localStorage.setItem('campusprep_demo_role', 'ADMINISTRATOR');
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({user: {id: '1', role: 'VERIFIED_CONTRIBUTOR'}, csrfToken: 'test'})));
  render(<AuthProvider><Status /></AuthProvider>);
  expect(await screen.findByText('VERIFIED_CONTRIBUTOR')).toBeInTheDocument();
});

it('keeps public access when session restoration fails', async () => {
  localStorage.setItem('campusprep_demo_role', 'ADMINISTRATOR');
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')));
  render(<AuthProvider><Status /></AuthProvider>);
  expect(await screen.findByText('PUBLIC_VISITOR')).toBeInTheDocument();
});
