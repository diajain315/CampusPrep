import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ModerationDashboard } from '@/features/moderation/ModerationDashboard';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient } from '@/lib/api/client';

vi.spyOn(apiClient, 'getModerationReports').mockResolvedValue([
  {
    id: 'rep-1',
    targetContentType: 'INTERVIEW_EXPERIENCE',
    targetObjectId: 'exp-1',
    targetTitle: 'Sprinklr Interview Experience',
    reporterPseudonym: 'CampusExplorer_12',
    severity: 'URGENT',
    reason: 'LEGAL_OR_NDA_VIOLATION',
    details: 'Contains proprietary test link',
    status: 'PENDING_REVIEW',
    createdAt: '2026-01-10T10:00:00Z',
  },
]);
vi.spyOn(apiClient, 'getModerationRevisions').mockResolvedValue([]);

describe('ModerationDashboard Component', () => {
  it('renders moderation queue with risk-aware severity indicators when role is Moderator', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({user: {id: '1', role: 'MODERATOR'}, csrfToken: 'test'})));

    render(
      <AuthProvider>
        <ModerationDashboard />
      </AuthProvider>
    );

    expect(await screen.findByText('Content Moderation Center')).toBeInTheDocument();
    expect(screen.getByText(/URGENT RISK/i)).toBeInTheDocument();
    expect(screen.getByText(/LEGAL OR NDA VIOLATION/i)).toBeInTheDocument();
  });
});
