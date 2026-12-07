import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { DriveManagementSection } from '@/features/admin/DriveManagementSection';

describe('DriveManagementSection', () => {
  it('populates Select Company dropdown from admin API and disables Create Drive until selected', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation(async (url: string) => {
        if (url.includes('/api/v1/admin/companies/')) {
          return Response.json({ companies: [{ id: '10', name: 'Integrella' }] });
        }
        return Response.json({ drives: [] });
      })
    );

    render(
      <DriveManagementSection
        programmes={[{ id: 1, code: 'BTECH_ICT', name: 'B.Tech ICT' }]}
        cycles={[{ id: 1, label: '2026–27', endYear: 2027 }]}
        onFeedback={() => {}}
        onGoToCompanies={() => {}}
      />
    );

    expect(await screen.findByText('Integrella')).toBeInTheDocument();
    const createBtn = screen.getByRole('button', { name: /Create Drive/i });
    expect(createBtn).toBeDisabled();
  });
});
