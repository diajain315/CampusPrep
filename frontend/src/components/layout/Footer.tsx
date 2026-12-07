import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { BrandLogo } from '@/components/ui/BrandLogo';
import { Modal } from '@/components/ui/Modal';
import { useAuth } from '@/context/AuthContext';

type FooterModalType = 'ABOUT' | 'PRIVACY' | 'MODERATION' | null;

const MODAL_CONTENT: Record<Exclude<FooterModalType, null>, { title: string; subtitle: string; body: React.ReactNode }> = {
  ABOUT: {
    title: 'About CampusPrep & Platform Scope',
    subtitle: 'Dhirubhai Ambani University • Student Placement Preparation',
    body: (
      <div className="space-y-4 text-xs text-slate-600 leading-relaxed">
        <p>
          CampusPrep preserves historical campus drives, selection round timelines, interview logs, alumni company reviews, and curated preparation resources for Dhirubhai Ambani University students.
        </p>
        <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg space-y-1">
          <div className="font-semibold text-slate-900">What CampusPrep Is Not</div>
          <p>
            CampusPrep is exclusively a preparation resource. It does not process job applications, collect resumes, schedule interviews, or replace official DAU Placement Cell communications.
          </p>
        </div>
      </div>
    ),
  },
  PRIVACY: {
    title: 'Privacy & Stable Pseudonyms',
    subtitle: 'How contributor identity is protected on CampusPrep',
    body: (
      <div className="space-y-4 text-xs text-slate-600 leading-relaxed">
        <p>
          Contributors verify control of an active <code className="bg-slate-100 px-1 rounded">@dau.ac.in</code> Google account before authoring campus intelligence.
        </p>
        <ul className="space-y-1.5 list-disc pl-4">
          <li>Real names, institutional emails, and student IDs are never exposed on public pages.</li>
          <li>Public posts display only a non-identifying <strong>Stable Pseudonym</strong> and affiliation label.</li>
          <li>Interview logs show only the recruitment cycle year rather than exact submission timestamps.</li>
          <li>Alumni workplace reviews generalize roles into broad role families and tenure bands.</li>
        </ul>
      </div>
    ),
  },
  MODERATION: {
    title: 'Moderation & Quality Standards',
    subtitle: 'Keeping campus placement records accurate and safe',
    body: (
      <div className="space-y-4 text-xs text-slate-600 leading-relaxed">
        <ul className="space-y-1.5 list-disc pl-4">
          <li><strong>Pre-publication review:</strong> Campus drives, interview experiences, and alumni reviews are checked by moderators before appearing publicly.</li>
          <li><strong>Sequential selection rounds:</strong> Selection rounds follow a strict 1..N progression per job role with no numbering gaps.</li>
          <li><strong>Community reporting:</strong> Any student can flag inaccurate, abusive, or NDA-violating content for moderator triage.</li>
          <li><strong>Revision review:</strong> Edits to already-published experiences wait in moderation while the live version stays visible.</li>
        </ul>
      </div>
    ),
  },
};

export const Footer: React.FC = () => {
  const { role } = useAuth();
  const isAdmin = role === 'ADMINISTRATOR';
  const [activeModal, setActiveModal] = useState<FooterModalType>(null);
  const currentModal = activeModal ? MODAL_CONTENT[activeModal] : null;

  return (
    <>
      <footer className="bg-navy-900 text-slate-300 mt-16 border-t border-slate-800 text-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
            {/* Col 1: Brand & Mission */}
            <div className="space-y-3 sm:col-span-2 lg:col-span-1">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-white p-1.5 flex items-center justify-center shrink-0">
                  <BrandLogo className="w-full h-full" />
                </div>
                <div>
                  <div className="font-bold text-white text-sm tracking-tight">
                    CampusPrep <span className="text-emerald-400 font-semibold">DAU</span>
                  </div>
                  <div className="text-[11px] text-slate-400">Placement Intelligence</div>
                </div>
              </div>
              <p className="text-slate-400 leading-relaxed">
                Preserving campus drive histories, selection rounds, and candid candidate insights for Dhirubhai Ambani University students and alumni.
              </p>
              <p className="text-[11px] text-emerald-400 font-medium">
                Verified @dau.ac.in community • Stable Pseudonyms
              </p>
            </div>

            {/* Col 2: Account & Participation */}
            <div className="space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-white">
                Participate
              </h3>
              <ul className="space-y-2 text-slate-400">
                <li>
                  <Link to="/contribute" className="hover:text-white transition-colors">
                    Share Placement Intelligence
                  </Link>
                </li>
                <li>
                  <Link to="/profile" className="hover:text-white transition-colors">
                    Your Pseudonym Profile
                  </Link>
                </li>
              </ul>
            </div>

            {/* Col 3: Trust & Governance */}
            <div className="space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-white">
                Trust &amp; Governance
              </h3>
              <ul className="space-y-2 text-slate-400">
                <li>
                  <button
                    type="button"
                    onClick={() => setActiveModal('ABOUT')}
                    className="hover:text-white transition-colors text-left"
                  >
                    About &amp; Platform Scope
                  </button>
                </li>
                <li>
                  <button
                    type="button"
                    onClick={() => setActiveModal('PRIVACY')}
                    className="hover:text-white transition-colors text-left"
                  >
                    Privacy &amp; Pseudonyms
                  </button>
                </li>
                <li>
                  <button
                    type="button"
                    onClick={() => setActiveModal('MODERATION')}
                    className="hover:text-white transition-colors text-left"
                  >
                    Moderation Standards
                  </button>
                </li>
                {isAdmin && (
                  <li>
                    <Link to="/admin/login" className="hover:text-emerald-300 transition-colors">
                      Placement Cell Admin Console
                    </Link>
                  </li>
                )}
              </ul>
            </div>

            {/* Col 4: Institution */}
            <div className="space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-white">
                Institution
              </h3>
              <div className="space-y-2 text-slate-400 leading-relaxed">
                <p className="text-slate-300 font-medium">
                  Dhirubhai Ambani University (DAU)
                </p>
                <p>Gandhinagar, Gujarat</p>
                <p className="text-[11px] text-slate-500 pt-1">
                  Built exclusively for student placement preparation. Does not process job applications or replace official Placement Cell communications.
                </p>
              </div>
            </div>
          </div>

          <div className="pt-6 border-t border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-2 text-slate-400 text-[11px]">
            <p>© {new Date().getFullYear()} CampusPrep • Dhirubhai Ambani University</p>
            <p>Built for DAU Students &amp; Alumni</p>
          </div>
        </div>
      </footer>

      <Modal
        isOpen={Boolean(currentModal)}
        onClose={() => setActiveModal(null)}
        title={currentModal?.title || ''}
        description={currentModal?.subtitle}
        maxWidth="lg"
      >
        {currentModal?.body}
      </Modal>
    </>
  );
};
