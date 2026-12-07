import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ExternalLink,
  Star,
  Bookmark,
  BookmarkCheck,
} from 'lucide-react';
import {
  Company,
  CampusDrive,
  InterviewExperience,
  CompanyReview,
  PreparationResource,
} from '@/types';
import { apiClient } from '@/lib/api/client';
import { useAuth } from '@/context/AuthContext';
import { Breadcrumbs } from '@/components/ui/Breadcrumbs';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Tabs } from '@/components/ui/Tabs';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { EmptyState } from '@/components/ui/EmptyState';
import { SelectionRoundTimeline } from '@/features/companies/SelectionRoundTimeline';
import { ExperienceCard } from '@/features/experiences/ExperienceCard';
import { ResourceCard } from '@/features/resources/ResourceCard';
import { CompanyLogo } from '@/components/ui/CompanyLogo';

export const CompanyDetailPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();
  const { role } = useAuth();

  const [company, setCompany] = useState<Company | null>(null);
  const [drives, setDrives] = useState<CampusDrive[]>([]);
  const [experiences, setExperiences] = useState<InterviewExperience[]>([]);
  const [reviews, setReviews] = useState<CompanyReview[]>([]);
  const [resources, setResources] = useState<PreparationResource[]>([]);
  const [loading, setLoading] = useState(true);

  const [selectedDriveId, setSelectedDriveId] = useState<string>('');
  const [activeTab, setActiveTab] = useState<'PROCESS' | 'EXPERIENCES' | 'REVIEWS'>('PROCESS');
  const [isBookmarked, setIsBookmarked] = useState(false);
  const [isBookmarkLoading, setIsBookmarkLoading] = useState(false);
  const [bookmarkNotice, setBookmarkNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!slug) return;

    const loadData = async () => {
      setLoading(true);
      try {
        const comp = await apiClient.getCompanyBySlug(slug);
        setCompany(comp);

        if (comp) {
          const [fetchedDrives, fetchedExp, fetchedReviews, fetchedRes, bookmarked] =
            await Promise.all([
              apiClient.getDrivesByCompany(slug),
              apiClient.getInterviewExperiences({ companySlug: slug }),
              apiClient.getCompanyReviews(comp.id),
              apiClient.getResources(undefined, comp.name),
              apiClient.isBookmarked('COMPANY', comp.id),
            ]);

          setDrives(fetchedDrives);
          if (fetchedDrives.length > 0) {
            setSelectedDriveId(fetchedDrives[0].id);
          }
          setExperiences(fetchedExp);
          setReviews(fetchedReviews);
          setResources(fetchedRes);
          setIsBookmarked(bookmarked);
        }
      } finally {
        setLoading(false);
      }
    };

    loadData();
  }, [slug]);

  const handleBookmarkToggle = async () => {
    if (!company) return;
    if (role === 'PUBLIC_VISITOR') {
      setBookmarkNotice(
        'Sign in with your DAU Google account to save bookmarks to your Personal Workspace.'
      );
      return;
    }
    setBookmarkNotice(null);
    setIsBookmarkLoading(true);
    try {
      const res = await apiClient.toggleBookmark({
        contentType: 'COMPANY',
        objectId: company.id,
        title: company.name,
        subtitle: company.industry,
        link: `/companies/${company.slug}`,
      });
      setIsBookmarked(res.bookmarked);
    } finally {
      setIsBookmarkLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <LoadingSpinner size="lg" label="Loading Company Profile & Campus Drive intelligence..." />
      </div>
    );
  }

  if (!company) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <EmptyState
          title="Company Not Found"
          description="The requested Company Profile could not be found in the DAU directory."
          action={
            <Link to="/companies">
              <Button variant="primary" size="sm">
                Back to Companies
              </Button>
            </Link>
          }
        />
      </div>
    );
  }

  const selectedDrive = drives.find((d) => d.id === selectedDriveId) || drives[0];
  const driveExperiences = selectedDrive
    ? experiences.filter((e) => e.recruitmentYear === selectedDrive.recruitmentYear)
    : experiences;
  const visibleExperiences = driveExperiences.length > 0 ? driveExperiences : experiences;

  return (
    <div className="pb-14 space-y-6">
      {/* High-Contrast Corporate Header Banner */}
      <section className="relative overflow-hidden bg-navy-950 border-b border-slate-200">
        <img
          src="/images/corporate-atrium.jpg"
          alt="Corporate office atrium"
          className="absolute inset-0 w-full h-full object-cover object-center"
        />
        <div
          aria-hidden="true"
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(95deg, rgba(6, 18, 30, 0.94) 0%, rgba(15, 41, 66, 0.88) 60%, rgba(15, 41, 66, 0.78) 100%)',
          }}
        />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-5">
          <div className="[&_a]:text-slate-300 [&_a:hover]:text-white [&_span]:text-white [&_svg]:text-slate-400">
            <Breadcrumbs
              items={[
                { label: 'Companies Directory', path: '/companies' },
                { label: company.name },
              ]}
            />
          </div>

          <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
            <div className="flex items-start gap-4 max-w-3xl">
              <CompanyLogo company={company} size="lg" className="mt-0.5" />
              <div className="space-y-2 min-w-0">
                <div className="flex flex-wrap items-center gap-2.5">
                  <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
                    {company.name}
                  </h1>
                <span className="px-2.5 py-0.5 rounded-md text-xs font-medium bg-white/10 text-slate-100 border border-white/15">
                  {company.industry}
                </span>
                  {company.averageInterviewDifficulty && (
                    <Badge
                      variant={
                        company.averageInterviewDifficulty === 'HARD'
                          ? 'danger'
                          : company.averageInterviewDifficulty === 'MEDIUM'
                          ? 'warning'
                          : 'success'
                      }
                    >
                      {company.averageInterviewDifficulty} Difficulty
                    </Badge>
                  )}
                </div>
                <p className="text-xs sm:text-sm text-slate-100 leading-relaxed">{company.overview}</p>
                <div className="flex flex-wrap items-center gap-5 pt-1 text-xs text-slate-300">
                <span>
                  <strong className="text-white tabular-nums">{company.totalHistoricalDrives}</strong> Historical DAU Drives
                </span>
                {company.alumniOverallRating && (
                  <span className="inline-flex items-center gap-1">
                    <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
                    <strong className="text-white tabular-nums">
                      {company.alumniOverallRating.toFixed(1)}
                    </strong>{' '}
                    Alumni Rating
                  </span>
                )}
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5 shrink-0">
              <Button
                variant={isBookmarked ? 'primary' : 'secondary'}
                size="sm"
                onClick={handleBookmarkToggle}
                isLoading={isBookmarkLoading}
                leftIcon={
                  isBookmarked ? (
                    <BookmarkCheck className="w-4 h-4" />
                  ) : (
                    <Bookmark className="w-4 h-4" />
                  )
                }
              >
                {isBookmarked ? 'Bookmarked' : 'Bookmark'}
              </Button>
              {company.websiteUrl && (
                <a
                  href={company.websiteUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="cp-btn-secondary text-xs px-3 py-1.5 gap-1.5"
                >
                  <span>Website</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              )}
            </div>
          </div>
        </div>
      </section>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
        {bookmarkNotice && (
          <div
            role="status"
            className="px-4 py-3 rounded-md bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-center justify-between gap-3"
          >
            <span>{bookmarkNotice}</span>
            <button
              type="button"
              onClick={() => setBookmarkNotice(null)}
              className="text-amber-800 hover:text-amber-950 font-semibold"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Focused Tabs */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <Tabs
            activeTab={activeTab}
            onChange={(tab) => setActiveTab(tab as typeof activeTab)}
            tabs={[
              { id: 'PROCESS', label: 'Selection Process & Roles' },
              { id: 'EXPERIENCES', label: 'Interview Experiences', count: visibleExperiences.length },
              { id: 'REVIEWS', label: 'Reviews & Prep', count: reviews.length + resources.length },
            ]}
          />
          <Link to="/contribute" className="text-xs font-semibold text-brand-600 hover:text-brand-700 shrink-0">
            + Add Experience
          </Link>
        </div>

        {/* Tab 1: Selection Process & Job Roles */}
        {activeTab === 'PROCESS' && (
          <section className="space-y-6">
            {drives.length > 0 && (
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-slate-500 mr-1">Recruitment Cycle:</span>
                {drives.map((drive) => {
                  const active = selectedDrive?.id === drive.id;
                  return (
                    <button
                      key={drive.id}
                      type="button"
                      onClick={() => setSelectedDriveId(drive.id)}
                      className={`px-3 py-1 rounded-md text-xs font-semibold tabular-nums transition-colors ${
                        active
                          ? 'bg-brand-600 text-white'
                          : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
                      }`}
                    >
                      Cycle {drive.recruitmentYear}
                    </button>
                  );
                })}
              </div>
            )}

            {selectedDrive ? (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                {/* Roles & Eligibility */}
                <div className="lg:col-span-5 bg-white border border-slate-200 rounded-lg p-5 space-y-4">
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="text-sm font-bold text-navy-800">
                      Job Roles &amp; Compensation
                    </h2>
                    <Badge variant="brand">Cycle {selectedDrive.recruitmentYear}</Badge>
                  </div>

                  {selectedDrive.eligibilitySummary && (
                    <details className="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-md p-3">
                      <summary className="font-semibold text-slate-900 cursor-pointer">
                        Eligibility Criteria
                      </summary>
                      <p className="mt-2 leading-relaxed">{selectedDrive.eligibilitySummary}</p>
                    </details>
                  )}

                  {selectedDrive.jobRoles.length > 0 && (
                    <div className="space-y-2.5">
                      {selectedDrive.jobRoles.map((jr) => (
                        <div
                          key={jr.id}
                          className="border border-slate-200 rounded-md p-3 bg-white flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                        >
                          <div className="min-w-0">
                            <div className="text-sm font-semibold text-slate-900 truncate">
                              {jr.title}
                            </div>
                            <div className="text-[11px] text-slate-500">
                              {jr.roleType.replace(/_/g, ' ')}
                              {jr.jobLocation ? ` • ${jr.jobLocation}` : ''}
                            </div>
                          </div>
                          <div className="text-left sm:text-right shrink-0">
                            <div className="text-sm font-bold text-navy-800 tabular-nums">
                              {jr.totalCtc != null && `Annual CTC: ${jr.currency} ${jr.totalCtc}`}
                              {jr.monthlyStipend != null && `Stipend: ${jr.currency} ${jr.monthlyStipend}`}
                            </div>
                            {jr.baseSalary != null && (
                              <div className="text-[11px] text-slate-500 tabular-nums">
                                Annual base: {jr.currency} {jr.baseSalary}
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Ordered Selection Rounds (1..N) */}
                <div className="lg:col-span-7 bg-white border border-slate-200 rounded-lg p-5 space-y-4">
                  <h2 className="text-sm font-bold text-navy-800">
                    Role-specific selection rounds
                  </h2>
                  {selectedDrive.jobRoles.map((jr) => (
                    <section key={jr.id} className="space-y-3">
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        {jr.title}
                      </h3>
                      {(jr as any).selectionRounds || jr.selectionProcess?.rounds ? (
                        <SelectionRoundTimeline
                          rounds={(jr as any).selectionRounds || jr.selectionProcess?.rounds || []}
                        />
                      ) : (
                        <p className="text-xs text-slate-500">Selection process unavailable.</p>
                      )}
                    </section>
                  ))}
                </div>
              </div>
            ) : (
              <EmptyState
                title="No Campus Drives recorded yet"
                description="Historical Campus Drive records for this company have not been added yet."
              />
            )}
          </section>
        )}

        {/* Tab 2: Interview Experiences */}
        {activeTab === 'EXPERIENCES' && (
          <section className="space-y-4">
            {visibleExperiences.length > 0 ? (
              <div className="space-y-4">
                {visibleExperiences.map((exp) => (
                  <ExperienceCard key={exp.id} experience={exp} showCompanyLink={false} />
                ))}
              </div>
            ) : (
              <EmptyState
                title="No Interview Experiences yet"
                description="Be the first verified DAU candidate to share your Selection Round experience."
                action={
                  <Link to="/contribute">
                    <Button variant="primary" size="sm">
                      Share Experience
                    </Button>
                  </Link>
                }
              />
            )}
          </section>
        )}

        {/* Tab 3: Reviews & Prep */}
        {activeTab === 'REVIEWS' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <section className="lg:col-span-6 space-y-4">
              <h2 className="text-base font-bold text-navy-800">
                Company Reviews ({reviews.length})
              </h2>
              {reviews.length > 0 ? (
                <div className="space-y-3">
                  {reviews.map((rev) => (
                    <div
                      key={rev.id}
                      className="bg-white border border-slate-200 rounded-lg p-4 space-y-2.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-slate-900">
                          {rev.jobRoleFamily.replace(/_/g, ' ')}
                        </span>
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-navy-800 tabular-nums">
                          <Star className="w-3.5 h-3.5 text-dau-gold fill-dau-gold" />
                          {rev.ratingOverall.toFixed(1)}
                        </span>
                      </div>
                      <p className="text-xs text-slate-700 leading-relaxed">{rev.pros}</p>
                      {rev.cons && (
                        <p className="text-xs text-slate-500 leading-relaxed">
                          <span className="font-medium text-slate-700">Note: </span>
                          {rev.cons}
                        </p>
                      )}
                      <div className="flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-slate-100">
                        <span className="font-mono">{rev.author.stablePseudonym}</span>
                        <span>{rev.tenureBand}</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="bg-white border border-slate-200 rounded-lg p-4 text-xs text-slate-500">
                  No alumni Company Reviews submitted yet.
                </div>
              )}
            </section>

            <section className="lg:col-span-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-navy-800">
                  Preparation Resources ({resources.length})
                </h2>
                <Link
                  to="/resources"
                  className="text-xs font-semibold text-brand-600 hover:text-brand-700"
                >
                  View all
                </Link>
              </div>
              {resources.length > 0 ? (
                <div className="space-y-3">
                  {resources.map((res) => (
                    <ResourceCard key={res.id} resource={res} />
                  ))}
                </div>
              ) : (
                <div className="bg-white border border-slate-200 rounded-lg p-4 text-xs text-slate-500">
                  No company-specific resources yet. Browse all{' '}
                  <Link to="/resources" className="text-brand-600 font-semibold hover:underline">
                    Preparation Resources
                  </Link>
                  .
                </div>
              )}
            </section>
          </div>
        )}
      </div>
    </div>
  );
};
