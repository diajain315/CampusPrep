import React, { useState } from 'react';
import { Tabs } from '@/components/ui/Tabs';
import { Breadcrumbs } from '@/components/ui/Breadcrumbs';
import { ContributeExperienceForm } from '@/features/contributions/ContributeExperienceForm';
import { ContributeReviewForm } from '@/features/contributions/ContributeReviewForm';
import { ContributeResourceForm } from '@/features/contributions/ContributeResourceForm';
import { ProposeCompanyModal } from '@/features/contributions/ProposeCompanyModal';
import { useAuth } from '@/context/AuthContext';

export const ContributePage: React.FC = () => {
  const { currentUser } = useAuth();
  const canProposeCompany = Boolean(currentUser?.is_verified_contributor);
  const [activeTab, setActiveTab] = useState<'EXPERIENCE' | 'REVIEW' | 'RESOURCE'>('EXPERIENCE');
  const [isProposeModalOpen, setIsProposeModalOpen] = useState(false);

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <Breadcrumbs items={[{ label: 'Contribute Intelligence' }]} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-200">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
            Contribute Placement Intelligence
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            Empower your juniors and peers with structured, verified recruitment insights.
          </p>
        </div>

        {canProposeCompany && (
          <button
            onClick={() => setIsProposeModalOpen(true)}
            className="text-xs text-brand-600 hover:text-brand-800 font-semibold underline self-start sm:self-auto"
          >
            + Propose New Company
          </button>
        )}
      </div>

      <Tabs
        activeTab={activeTab}
        onChange={(tab) => setActiveTab(tab as typeof activeTab)}
        tabs={[
          {
            id: 'EXPERIENCE',
            label: 'Interview Experience (Candidates)',
          },
          {
            id: 'REVIEW',
            label: 'Company Review (Alumni Contributor Only)',
          },
          {
            id: 'RESOURCE',
            label: 'Preparation Resource',
          },
        ]}
      />

      <div className="cp-card p-6 sm:p-8 border border-slate-200 bg-white">
        {activeTab === 'EXPERIENCE' && <ContributeExperienceForm />}
        {activeTab === 'REVIEW' && <ContributeReviewForm />}
        {activeTab === 'RESOURCE' && <ContributeResourceForm />}
      </div>

      {/* Propose Company Modal */}
      <ProposeCompanyModal
        isOpen={isProposeModalOpen}
        onClose={() => setIsProposeModalOpen(false)}
      />
    </div>
  );
};
