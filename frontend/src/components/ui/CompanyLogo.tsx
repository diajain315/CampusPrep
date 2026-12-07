import React, { useEffect, useState } from 'react';
import { Company } from '@/types';

const KNOWN_DOMAINS: Record<string, string> = {
  amazon: 'amazon.com',
  'amazon.jobs': 'amazon.com',
  integrella: 'integrella.com',
  'tcs-digital': 'tcs.com',
  'crest-data-systems': 'crestdatasys.com',
  'morgan-stanley': 'morganstanley.com',
  oracle: 'oracle.com',
  sprinklr: 'sprinklr.com',
  google: 'google.com',
  microsoft: 'microsoft.com',
  atlassian: 'atlassian.com',
  'goldman-sachs': 'goldmansachs.com',
  'de-shaw': 'deshaw.com',
};

const MONOGRAM_TONES = [
  'bg-brand-50 text-brand-700 border-brand-200/80',
  'bg-sky-50 text-sky-700 border-sky-200/80',
  'bg-indigo-50 text-indigo-700 border-indigo-200/80',
  'bg-emerald-50 text-emerald-700 border-emerald-200/80',
  'bg-amber-50 text-amber-700 border-amber-200/80',
];

export function extractCompanyDomain(
  company: Pick<Company, 'slug' | 'websiteUrl'>
): string | null {
  if (company.websiteUrl) {
    try {
      const url = new URL(
        company.websiteUrl.startsWith('http') ? company.websiteUrl : `https://${company.websiteUrl}`
      );
      const host = url.hostname.replace(/^www\./i, '').toLowerCase();
      if (host) {
        return KNOWN_DOMAINS[host] || KNOWN_DOMAINS[company.slug] || host;
      }
    } catch {
      // Ignore malformed website strings and fall back to slug map
    }
  }
  return KNOWN_DOMAINS[company.slug] || null;
}

function resolveCompanyIconSrc(
  company: Pick<Company, 'slug' | 'logoUrl' | 'websiteUrl'>
): string | null {
  if (company.logoUrl && company.logoUrl.trim()) {
    return company.logoUrl.trim();
  }
  const domain = extractCompanyDomain(company);
  if (!domain) return null;
  return `https://www.google.com/s2/favicons?domain=${encodeURIComponent(domain)}&sz=128`;
}

export interface CompanyLogoProps {
  company: Pick<Company, 'name' | 'slug' | 'logoUrl' | 'websiteUrl'>;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

export const CompanyLogo: React.FC<CompanyLogoProps> = ({
  company,
  size = 'md',
  className = '',
}) => {
  const iconSrc = resolveCompanyIconSrc(company);
  const [imgFailed, setImgFailed] = useState(false);

  useEffect(() => {
    setImgFailed(false);
  }, [iconSrc]);

  const sizeClasses = {
    sm: 'w-9 h-9 rounded-lg text-sm p-1.5',
    md: 'w-11 h-11 rounded-lg text-base p-1.5',
    lg: 'w-14 h-14 rounded-xl text-xl p-2',
  }[size];

  const toneIndex =
    company.name.split('').reduce((acc, ch) => acc + ch.charCodeAt(0), 0) % MONOGRAM_TONES.length;
  const monogramTone = MONOGRAM_TONES[toneIndex];

  if (!iconSrc || imgFailed) {
    return (
      <div
        aria-hidden="true"
        className={`${sizeClasses} ${monogramTone} border flex items-center justify-center font-bold shrink-0 select-none ${className}`}
      >
        {company.name.charAt(0).toUpperCase()}
      </div>
    );
  }

  return (
    <div
      className={`${sizeClasses} bg-white border border-slate-200/90 shadow-xs flex items-center justify-center shrink-0 overflow-hidden ${className}`}
    >
      <img
        src={iconSrc}
        alt={`${company.name} logo`}
        loading="lazy"
        onError={() => setImgFailed(true)}
        className="w-full h-full object-contain"
      />
    </div>
  );
};
