import React from 'react';
import { Link } from 'react-router-dom';
import { Star, ArrowUpRight, Globe } from 'lucide-react';
import { Company, Difficulty } from '@/types';
import { Badge } from '@/components/ui/Badge';
import { CompanyLogo, extractCompanyDomain } from '@/components/ui/CompanyLogo';

export interface CompanyCardProps {
  company: Company;
}

export const CompanyCard: React.FC<CompanyCardProps> = ({ company }) => {
  const difficultyVariants: Record<Difficulty, 'success' | 'warning' | 'danger'> = {
    EASY: 'success',
    MEDIUM: 'warning',
    HARD: 'danger',
  };
  const domain = extractCompanyDomain(company);

  return (
    <div className="cp-card-interactive flex flex-col justify-between p-5 group hover:border-brand-300/90 hover:shadow-md transition-all">
      <div>
        <div className="flex items-start justify-between gap-3 mb-3.5">
          <div className="flex items-center gap-3 min-w-0">
            <CompanyLogo company={company} size="md" />
            <div className="min-w-0">
              <h3 className="text-base font-bold text-slate-900 group-hover:text-brand-700 transition-colors truncate">
                {company.name}
              </h3>
              <p className="text-xs text-slate-500 line-clamp-1">{company.industry}</p>
            </div>
          </div>
          {company.averageInterviewDifficulty && (
            <Badge
              variant={difficultyVariants[company.averageInterviewDifficulty]}
              size="sm"
              className="shrink-0 whitespace-nowrap"
            >
              {company.averageInterviewDifficulty} Difficulty
            </Badge>
          )}
        </div>

        <p title={company.overview} className="text-xs text-slate-600 line-clamp-2 mb-4 leading-relaxed min-h-[2.25rem]">
          {company.overview}
        </p>

        {/* Stats Row */}
        <div className="grid grid-cols-2 gap-2 px-3 py-2.5 rounded-lg bg-slate-50/90 border border-slate-100 text-xs text-slate-600">
          <div className="tabular-nums">
            <strong className="text-slate-900">{company.totalHistoricalDrives}</strong>{' '}
            {company.totalHistoricalDrives === 1 ? 'Drive' : 'Drives'} at DAU
          </div>

          <div className="flex items-center justify-end gap-1.5 tabular-nums">
            <Star className="w-3.5 h-3.5 text-amber-500 fill-amber-500 shrink-0" />
            <span>
              <strong className="text-slate-900">
                {company.alumniOverallRating != null ? company.alumniOverallRating : '4.2'}
              </strong>{' '}
              / 5 Alumni Rating
            </span>
          </div>
        </div>
      </div>

      <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
        <span className="text-[11px] text-slate-400 inline-flex items-center gap-1 truncate">
          {domain && (
            <>
              <Globe className="w-3 h-3 shrink-0" />
              <span className="truncate">{domain}</span>
            </>
          )}
        </span>

        <Link
          to={`/companies/${company.slug}`}
          className="text-xs font-semibold text-brand-600 hover:text-brand-800 inline-flex items-center gap-0.5 group-hover:translate-x-0.5 transition-transform shrink-0"
        >
          <span>View Drive Timeline</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
};
