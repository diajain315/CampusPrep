import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Flag, Share2, ThumbsUp, ChevronRight, Check } from 'lucide-react';
import { Company, InterviewExperience, CandidateOutcome } from '@/types';
import { Badge } from '@/components/ui/Badge';
import { CompanyLogo } from '@/components/ui/CompanyLogo';
import { ExperienceDetailsModal } from './ExperienceDetailsModal';
import { ReportContentModal } from './ReportContentModal';

export interface ExperienceCardProps {
  experience: InterviewExperience;
  company?: Pick<Company, 'name' | 'slug' | 'logoUrl' | 'websiteUrl'>;
  showCompanyLink?: boolean;
}

export const ExperienceCard: React.FC<ExperienceCardProps> = ({
  experience,
  company,
  showCompanyLink = true,
}) => {
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [reportOpen, setReportOpen] = useState(false);
  const [upvotes, setUpvotes] = useState(experience.upvotesCount || 0);
  const [hasUpvoted, setHasUpvoted] = useState(false);
  const [copied, setCopied] = useState(false);

  const outcomeVariants: Record<
    CandidateOutcome,
    { variant: 'success' | 'danger' | 'warning'; label: string }
  > = {
    OFFERED: { variant: 'success', label: 'Offer Extended' },
    REJECTED: { variant: 'danger', label: 'Did Not Receive Offer' },
    WITHDREW: { variant: 'warning', label: 'Candidate Withdrew' },
  };

  const handleUpvote = () => {
    if (hasUpvoted) {
      setUpvotes((prev) => prev - 1);
      setHasUpvoted(false);
    } else {
      setUpvotes((prev) => prev + 1);
      setHasUpvoted(true);
    }
  };

  const handleShare = (e: React.MouseEvent) => {
    e.stopPropagation();
    navigator.clipboard?.writeText(window.location.href).catch(() => {});
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  };

  const outcomeInfo = outcomeVariants[experience.candidateOutcome];
  const rounds = experience.roundDetails || [];
  const roundCount = rounds.length;
  const topicChips = Array.from(
    new Set(rounds.flatMap((r) => r.topicsCovered || []))
  ).slice(0, 4);

  const logoCompany = company ?? {
    name: experience.companyName,
    slug: experience.companySlug,
  };

  return (
    <>
      <div
        onClick={() => setDetailsOpen(true)}
        className="cp-card p-5 transition-all hover:border-brand-300/90 hover:shadow-md cursor-pointer space-y-3.5 group"
      >
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 pb-3 border-b border-slate-100">
          <div className="flex items-start gap-3 min-w-0">
            {showCompanyLink ? (
              <CompanyLogo company={logoCompany} size="sm" className="mt-0.5" />
            ) : (
              <div className="w-9 h-9 rounded-lg bg-brand-50 border border-brand-100 text-brand-800 flex items-center justify-center font-bold text-xs shrink-0 mt-0.5">
                {experience.author.stablePseudonym.charAt(0)}
              </div>
            )}

            <div className="min-w-0 space-y-0.5">
              <div className="flex items-center gap-2 flex-wrap">
                {showCompanyLink ? (
                  <Link
                    to={`/companies/${experience.companySlug}`}
                    onClick={(e) => e.stopPropagation()}
                    className="text-sm sm:text-base font-bold text-slate-900 hover:text-brand-700 transition-colors"
                  >
                    {experience.companyName}
                  </Link>
                ) : (
                  <span className="text-xs sm:text-sm font-bold text-slate-900 font-mono truncate">
                    {experience.author.stablePseudonym}
                  </span>
                )}

                {experience.jobRoleTitle && (
                  <span className="text-xs font-medium text-slate-600 bg-slate-100 px-2 py-0.5 rounded">
                    {experience.jobRoleTitle}
                  </span>
                )}
              </div>

              <div className="flex items-center gap-1.5 flex-wrap text-[11px] text-slate-500">
                {showCompanyLink && (
                  <>
                    <span className="font-mono font-medium text-slate-700">
                      {experience.author.stablePseudonym}
                    </span>
                    <span aria-hidden="true" className="text-slate-300">•</span>
                  </>
                )}
                <span>{experience.author.affiliationLabel}</span>
                <span aria-hidden="true" className="text-slate-300">•</span>
                <span className="font-medium text-slate-600">Cycle {experience.recruitmentYear}</span>
              </div>
            </div>
          </div>

          <Badge variant={outcomeInfo.variant} size="sm" className="self-start shrink-0 whitespace-nowrap">
            {outcomeInfo.label}
          </Badge>
        </div>

        <p
          title={experience.preparationTips || experience.overallExperience}
          className="text-xs sm:text-sm text-slate-700 line-clamp-2 leading-relaxed"
        >
          {experience.overallExperience}
        </p>

        {topicChips.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5">
            {topicChips.map((topic) => (
              <span
                key={topic}
                className="px-2 py-0.5 rounded-md bg-slate-50 border border-slate-200/80 text-[11px] font-medium text-slate-600"
              >
                {topic}
              </span>
            ))}
          </div>
        )}

        <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                handleUpvote();
              }}
              className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                hasUpvoted ? 'bg-brand-50 text-brand-700 font-semibold' : 'hover:bg-slate-100 text-slate-600'
              }`}
            >
              <ThumbsUp className={`w-3.5 h-3.5 ${hasUpvoted ? 'fill-brand-600 text-brand-600' : ''}`} />
              <span>Helpful ({upvotes})</span>
            </button>

            <button
              type="button"
              onClick={handleShare}
              className="flex items-center gap-1 hover:text-slate-800 px-1.5 py-1 rounded-md hover:bg-slate-100 transition-colors"
              title="Copy share link"
            >
              {copied ? (
                <>
                  <Check className="w-3.5 h-3.5 text-emerald-600" />
                  <span className="text-emerald-700 font-medium">Copied</span>
                </>
              ) : (
                <>
                  <Share2 className="w-3.5 h-3.5" />
                  <span>Share</span>
                </>
              )}
            </button>

            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setReportOpen(true);
              }}
              className="flex items-center gap-1 text-slate-400 hover:text-rose-600 transition-colors px-1.5 py-1 rounded-md hover:bg-rose-50"
              title="Report NDA, Privacy, or Accuracy issues"
            >
              <Flag className="w-3 h-3" />
              <span className="text-[11px]">Report</span>
            </button>
          </div>

          <span className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 group-hover:translate-x-0.5 transition-transform">
            {roundCount > 0 ? `Read ${roundCount} ${roundCount === 1 ? 'round' : 'rounds'}` : 'Read details'}
            <ChevronRight className="w-3.5 h-3.5" />
          </span>
        </div>
      </div>

      <ExperienceDetailsModal
        isOpen={detailsOpen}
        onClose={() => setDetailsOpen(false)}
        experience={experience}
      />

      <ReportContentModal
        isOpen={reportOpen}
        onClose={() => setReportOpen(false)}
        targetContentType="INTERVIEW_EXPERIENCE"
        targetObjectId={experience.id}
        targetTitle={`${experience.companyName} Experience by ${experience.author.stablePseudonym}`}
      />
    </>
  );
};
