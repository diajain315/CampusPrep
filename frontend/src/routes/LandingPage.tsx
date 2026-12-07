import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, ChevronRight } from 'lucide-react';
import { SearchInput } from '@/components/ui/SearchInput';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { apiClient } from '@/lib/api/client';
import { Company, InterviewExperience, PreparationResource } from '@/types';
import { ProposeCompanyModal } from '@/features/contributions/ProposeCompanyModal';
import { CompanyLogo } from '@/components/ui/CompanyLogo';
import { useAuth } from '@/context/AuthContext';

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { currentUser } = useAuth();
  const canProposeCompany = Boolean(currentUser?.is_verified_contributor);
  const [heroSearch, setHeroSearch] = useState('');
  const [isProposeModalOpen, setIsProposeModalOpen] = useState(false);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [experiences, setExperiences] = useState<InterviewExperience[]>([]);
  const [resources, setResources] = useState<PreparationResource[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiClient.getCompanies(),
      apiClient.getInterviewExperiences(),
      apiClient.getResources(),
    ])
      .then(([c, e, r]) => {
        setCompanies(c);
        setExperiences(e);
        setResources(r);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleHeroSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (heroSearch.trim()) {
      navigate(`/companies?search=${encodeURIComponent(heroSearch.trim())}`);
    } else {
      navigate('/companies');
    }
  };

  return (
    <div className="pb-12">
      {/* Search-First Hero with High-Contrast Dark Scrim */}
      <section className="relative overflow-hidden bg-navy-950 border-b border-slate-200 min-h-[360px] sm:min-h-[420px] lg:min-h-[450px] flex items-center">
        <img
          src="/images/hero-campus.jpg"
          alt="DAU students collaborating on campus placement preparation"
          className="absolute inset-0 w-full h-full object-cover object-center"
        />
        <div
          aria-hidden="true"
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(95deg, rgba(6, 18, 30, 0.92) 0%, rgba(15, 41, 66, 0.84) 55%, rgba(15, 41, 66, 0.68) 100%)',
          }}
        />

        <div className="relative w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-16">
          <div className="max-w-2xl space-y-5">
            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
                Dhirubhai Ambani University
              </p>
              <h1 className="text-2xl sm:text-4xl lg:text-5xl font-bold tracking-tight text-white leading-[1.14]">
                Prepare smarter for DAU campus placements.
              </h1>
              <p className="text-sm sm:text-base text-slate-100 leading-relaxed">
                Look up past hiring rounds, senior interview questions, and curated prep guides in one place.
              </p>
            </div>

            <form onSubmit={handleHeroSearch} className="max-w-xl">
              <div className="flex flex-col sm:flex-row gap-2.5">
                <div className="flex-1">
                  <SearchInput
                    value={heroSearch}
                    onChange={setHeroSearch}
                    placeholder="Search a company (e.g., Sprinklr, Morgan Stanley, Oracle)..."
                    className="w-full"
                  />
                </div>
                <Button
                  type="submit"
                  variant="primary"
                  size="md"
                  className="w-full sm:w-auto"
                  rightIcon={<ArrowRight className="w-4 h-4" />}
                >
                  Search
                </Button>
              </div>
            </form>

            <div className="min-h-[34px] flex flex-wrap items-center gap-2 text-xs text-slate-200 pt-1">
              <span className="font-medium text-slate-300">Popular:</span>
              {loading ? (
                <>
                  {[1, 2, 3, 4].map((n) => (
                    <span
                      key={n}
                      className="h-6 w-20 rounded-md bg-white/15 animate-pulse"
                    />
                  ))}
                </>
              ) : (
                companies.slice(0, 5).map((comp) => (
                  <Link
                    key={comp.id}
                    to={`/companies/${comp.slug}`}
                    className="px-2.5 py-1 rounded-md bg-white/10 border border-white/20 text-white hover:bg-white/20 transition-colors"
                  >
                    {comp.name}
                  </Link>
                ))
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Quick 3-Step Guide for First-Time Visitors */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-8">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <Link
            to="/companies"
            className="bg-white border border-slate-200 rounded-lg p-4 hover:border-brand-300 transition-colors"
            title="Browse recruiting companies, past DAU drives, eligibility, and pay details"
          >
            <span className="text-[11px] font-bold text-brand-600 uppercase tracking-wider">Step 1</span>
            <h2 className="text-sm font-bold text-navy-800 mt-0.5">Pick a Company</h2>
            <p className="text-xs text-slate-500 mt-1">View past drives, roles, and pay.</p>
          </Link>

          <Link
            to="/experiences"
            className="bg-white border border-slate-200 rounded-lg p-4 hover:border-brand-300 transition-colors"
            title="Read round-by-round coding problems and interview strategies shared by seniors"
          >
            <span className="text-[11px] font-bold text-brand-600 uppercase tracking-wider">Step 2</span>
            <h2 className="text-sm font-bold text-navy-800 mt-0.5">Read Past Rounds</h2>
            <p className="text-xs text-slate-500 mt-1">See real interview rounds &amp; questions.</p>
          </Link>

          <Link
            to="/workspace"
            className="bg-white border border-slate-200 rounded-lg p-4 hover:border-brand-300 transition-colors"
            title="Save companies and track your preparation tasks privately"
          >
            <span className="text-[11px] font-bold text-brand-600 uppercase tracking-wider">Step 3</span>
            <h2 className="text-sm font-bold text-navy-800 mt-0.5">Track Your Prep</h2>
            <p className="text-xs text-slate-500 mt-1">Save resources and prep tasks.</p>
          </Link>
        </div>
      </section>

      {/* Main Intelligence Grid: Companies List + Recent Experiences */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-8 sm:pt-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-8 items-start">
          {/* Left: Recruiting Companies Index (7 cols) */}
          <div className="lg:col-span-7 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
              <h2 className="text-base sm:text-lg font-bold text-navy-800 tracking-tight">
                Recruiting Companies
              </h2>
              <div className="flex items-center gap-3">
                {canProposeCompany && (
                  <button
                    type="button"
                    onClick={() => setIsProposeModalOpen(true)}
                    className="text-xs font-medium text-slate-600 hover:text-brand-700"
                  >
                    + Propose Company
                  </button>
                )}
                <Link
                  to="/companies"
                  className="text-xs font-semibold text-brand-600 hover:text-brand-700 inline-flex items-center gap-1"
                >
                  View all <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-200">
              {companies.slice(0, 5).map((company) => (
                <Link
                  key={company.id}
                  to={`/companies/${company.slug}`}
                  title={company.overview}
                  className="flex items-center justify-between gap-3 sm:gap-4 p-4 hover:bg-slate-50/80 transition-colors group"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <CompanyLogo company={company} size="sm" />
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-slate-900 group-hover:text-brand-700 truncate">
                        {company.name}
                      </div>
                      <div className="text-xs text-slate-500 truncate">{company.industry}</div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2.5 sm:gap-3 shrink-0">
                    <div className="text-right hidden sm:block">
                      <div className="text-xs font-semibold text-slate-900 tabular-nums">
                        {company.totalHistoricalDrives} {company.totalHistoricalDrives === 1 ? 'Drive' : 'Drives'}
                      </div>
                      {company.averageInterviewDifficulty && (
                        <div className="text-[11px] text-slate-500">
                          {company.averageInterviewDifficulty}
                        </div>
                      )}
                    </div>
                    <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-brand-600" />
                  </div>
                </Link>
              ))}
            </div>
          </div>

          {/* Right: Recent Interview Experiences (5 cols) */}
          <div className="lg:col-span-5 space-y-4">
            <div className="flex items-center justify-between gap-2 border-b border-slate-200 pb-3">
              <h2 className="text-base sm:text-lg font-bold text-navy-800 tracking-tight">
                Recent Experiences
              </h2>
              <Link
                to="/experiences"
                className="text-xs font-semibold text-brand-600 hover:text-brand-700 inline-flex items-center gap-1 shrink-0"
              >
                Browse all <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="space-y-3">
              {experiences.slice(0, 3).map((exp) => (
                <Link
                  key={exp.id}
                  to={`/companies/${exp.companySlug}`}
                  title={exp.preparationTips || exp.overallExperience}
                  className="block bg-white border border-slate-200 rounded-lg p-4 hover:border-brand-300 transition-colors space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900 truncate">
                      {exp.companyName}
                    </span>
                    <Badge
                      variant={
                        exp.candidateOutcome === 'OFFERED'
                          ? 'success'
                          : exp.candidateOutcome === 'REJECTED'
                          ? 'danger'
                          : 'neutral'
                      }
                      size="sm"
                    >
                      {exp.candidateOutcome}
                    </Badge>
                  </div>
                  <p className="text-xs text-slate-600 line-clamp-1">
                    {exp.preparationTips || exp.overallExperience}
                  </p>
                  <div className="flex items-center justify-between text-[11px] text-slate-400 pt-0.5">
                    <span className="truncate mr-2">{exp.author.stablePseudonym}</span>
                    <span className="tabular-nums shrink-0">
                      Cycle {exp.recruitmentYear} • {exp.roundDetails.length} rounds
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Preparation Resources Strip */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-10 space-y-4">
        <div className="flex items-center justify-between gap-2 border-b border-slate-200 pb-3">
          <h2 className="text-base sm:text-lg font-bold text-navy-800 tracking-tight">
            Preparation Resources
          </h2>
          <Link
            to="/resources"
            className="text-xs font-semibold text-brand-600 hover:text-brand-700 inline-flex items-center gap-1 shrink-0"
          >
            All resources <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {resources.slice(0, 3).map((res) => (
            <a
              key={res.id}
              href={res.url}
              target="_blank"
              rel="noopener noreferrer"
              title={res.description}
              className="bg-white border border-slate-200 rounded-lg p-4 hover:border-brand-300 transition-colors space-y-1.5"
            >
              <div className="flex items-center justify-between gap-2">
                <Badge variant="neutral" size="sm">
                  {res.topic.replace(/_/g, ' ')}
                </Badge>
                <span className="text-[11px] text-slate-400 truncate">{res.author.stablePseudonym}</span>
              </div>
              <h3 className="text-sm font-semibold text-slate-900 line-clamp-1">{res.title}</h3>
            </a>
          ))}
        </div>
      </section>

      {/* Contribution Callout */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-10">
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden grid grid-cols-1 md:grid-cols-12 items-center">
          <div className="md:col-span-4 h-44 md:h-full">
            <img
              src="/images/campus-community.jpg"
              alt="DAU seniors sharing interview preparation insights"
              className="w-full h-full object-cover"
            />
          </div>
          <div className="md:col-span-8 p-6 sm:p-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <h3 className="text-sm sm:text-base font-bold text-navy-800">
                Interviewed recently? Help the next batch.
              </h3>
              <p className="text-xs text-slate-600 max-w-lg">
                Share your selection rounds safely under a Stable Pseudonym—your identity stays private.
              </p>
            </div>
            <Link to="/contribute" className="shrink-0">
              <Button variant="primary" size="sm" className="w-full sm:w-auto">
                Share Experience
              </Button>
            </Link>
          </div>
        </div>
      </section>

      <ProposeCompanyModal
        isOpen={isProposeModalOpen}
        onClose={() => setIsProposeModalOpen(false)}
      />
    </div>
  );
};
