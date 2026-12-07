import React, { useState, useEffect } from 'react';
import { SlidersHorizontal, X, Check } from 'lucide-react';

import { UserRole } from '@/types';

const ROLE_OPTIONS: { role: UserRole; label: string; desc: string }[] = [
  { role: 'PUBLIC_VISITOR', label: 'Public Visitor', desc: 'Read-only access' },
  { role: 'REGISTERED_USER', label: 'Registered User', desc: 'Workspace & Bookmarks' },
  { role: 'VERIFIED_CONTRIBUTOR', label: 'Verified Contributor', desc: '@dau.ac.in verified' },
  { role: 'ALUMNI_CONTRIBUTOR', label: 'Alumni Contributor', desc: 'Company reviews qualified' },
  { role: 'MODERATOR', label: 'Moderator', desc: 'Moderation Queue & reports' },
  { role: 'ADMINISTRATOR', label: 'Administrator', desc: 'Full institutional authority' },
];

export const DevPersonaPanel: React.FC<{role: UserRole; switchRole: (role: UserRole) => void}> = ({role, switchRole}) => {

  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) setIsOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isOpen]);

  const activeLabel = ROLE_OPTIONS.find((r) => r.role === role)?.label ?? role;

  return (
    <div className="fixed bottom-4 right-4 z-50">
      {isOpen ? (
        <div
          className="w-72 bg-white border border-slate-200 rounded-lg shadow-lg overflow-hidden"
          role="dialog"
          aria-label="Development Persona Switcher"
        >
          <div className="flex items-center justify-between px-3 py-2 bg-navy-800 text-white">
            <div className="flex items-center gap-2">
              <span className="px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider bg-dau-gold text-navy-950 rounded">
                DEV
              </span>
              <span className="text-xs font-semibold">Simulated Persona</span>
            </div>
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              aria-label="Close dev persona panel"
              className="p-1 rounded text-slate-300 hover:text-white hover:bg-white/10"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="p-1.5 space-y-0.5 max-h-80 overflow-y-auto">
            {ROLE_OPTIONS.map((item) => {
              const isSelected = item.role === role;
              return (
                <button
                  key={item.role}
                  type="button"
                  onClick={() => {
                    switchRole(item.role);
                    setIsOpen(false);
                  }}
                  className={`w-full text-left px-2.5 py-1.5 rounded-md text-xs flex items-center justify-between transition-colors ${
                    isSelected
                      ? 'bg-brand-50 text-brand-700 font-semibold'
                      : 'text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <div>
                    <div>{item.label}</div>
                    <div className="text-[11px] text-slate-500 font-normal">{item.desc}</div>
                  </div>
                  {isSelected && <Check className="w-3.5 h-3.5 text-brand-600 shrink-0" />}
                </button>
              );
            })}
          </div>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          className="inline-flex items-center gap-2 px-3 py-1.5 rounded-md bg-navy-800 text-white text-xs font-medium border border-navy-900 shadow-sm hover:bg-navy-900 transition-colors"
          title="Switch simulated development persona"
        >
          <span className="px-1 py-0.5 text-[9px] font-bold uppercase bg-dau-gold text-navy-950 rounded">
            DEV
          </span>
          <SlidersHorizontal className="w-3.5 h-3.5 text-slate-300" />
          <span>{activeLabel}</span>
        </button>
      )}
    </div>
  );
};

