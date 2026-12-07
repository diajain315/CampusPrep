import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Company, InterviewExperience } from '@/types';
import { apiClient } from '@/lib/api/client';
import { ExperienceCard } from '@/features/experiences/ExperienceCard';
import { PageHero } from '@/components/ui/PageHero';
import { SearchInput } from '@/components/ui/SearchInput';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';

export const ExperiencesPage: React.FC = () => {
  const [experiences, setExperiences] = useState<InterviewExperience[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [loading, setLoading] = useState(true);

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCompanySlug, setSelectedCompanySlug] = useState('ALL');
  const [selectedOutcome, setSelectedOutcome] = useState('ALL');
  const [selectedYear, setSelectedYear] = useState('ALL');

  useEffect(() => {
    apiClient.getCompanies().then(setCompanies);
  }, []);

  useEffect(() => {
    const fetchExperiences = async () => {
      setLoading(true);
      try {
        const data = await apiClient.getInterviewExperiences({
          companySlug: selectedCompanySlug !== 'ALL' ? selectedCompanySlug : undefined,
          candidateOutcome: selectedOutcome !== 'ALL' ? selectedOutcome : undefined,
          recruitmentYear: selectedYear !== 'ALL' ? Number(selectedYear) : undefined,
          searchQuery: searchQuery || undefined,
        });
        setExperiences(data);
      } finally {
        setLoading(false);
      }
    };

    fetchExperiences();
  }, [searchQuery, selectedCompanySlug, selectedOutcome, selectedYear]);

  const companiesBySlug = React.useMemo(
    () => new Map(companies.map((c) => [c.slug, c])),
    [companies]
  );

  return (
    <div className="pb-12">
      <PageHero
        title="Interview Experiences Directory"
        subtitle="First-hand candidate accounts from DAU Campus Drives across Selection Rounds."
        imageSrc="/images/campus-community.jpg"
        imageAlt="DAU seniors sharing interview experiences"
        breadcrumbs={[{ label: 'Interview Experiences' }]}
        action={
          <Link to="/contribute" className="block w-full sm:w-auto">
            <Button variant="primary" size="sm" className="w-full sm:w-auto">
              Share Your Experience
            </Button>
          </Link>
        }
      />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 space-y-5">

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
        <div className="flex flex-col md:flex-row gap-3">
          <div className="flex-1">
            <SearchInput
              value={searchQuery}
              onChange={setSearchQuery}
              placeholder="Search by questions asked, algorithm (e.g. Trie, Dijkstra), or topic..."
            />
          </div>

          <div className="flex flex-wrap sm:flex-nowrap gap-2 sm:gap-3">
            <div className="w-full sm:w-44">
              <select
                aria-label="Filter by Company"
                value={selectedCompanySlug}
                onChange={(e) => setSelectedCompanySlug(e.target.value)}
                className="cp-select text-xs font-medium"
              >
                <option value="ALL">All Companies</option>
                {companies.map((c) => (
                  <option key={c.id} value={c.slug}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="w-full sm:w-40">
              <select
                aria-label="Filter by Candidate Outcome"
                value={selectedOutcome}
                onChange={(e) => setSelectedOutcome(e.target.value)}
                className="cp-select text-xs font-medium"
              >
                <option value="ALL">All Outcomes</option>
                <option value="OFFERED">Offer Extended</option>
                <option value="REJECTED">Did Not Receive Offer</option>
                <option value="WITHDREW">Candidate Withdrew</option>
              </select>
            </div>

            <div className="w-full sm:w-36">
              <select
                aria-label="Filter by Recruitment Cycle Year"
                value={selectedYear}
                onChange={(e) => setSelectedYear(e.target.value)}
                className="cp-select text-xs font-medium"
              >
                <option value="ALL">All Cycles</option>
                <option value="2026">2026 Cycle</option>
                <option value="2025">2025 Cycle</option>
                <option value="2024">2024 Cycle</option>
                <option value="2023">2023 Cycle</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Results Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 font-medium px-1">
        <span>
          Showing <strong className="text-slate-800">{experiences.length}</strong> verified experiences
        </span>
        <div className="flex items-center gap-3">
          <span className="hidden sm:inline text-slate-400">
            Click any card for round-by-round questions
          </span>
          {(searchQuery || selectedCompanySlug !== 'ALL' || selectedOutcome !== 'ALL' || selectedYear !== 'ALL') && (
            <button
              type="button"
              onClick={() => {
                setSearchQuery('');
                setSelectedCompanySlug('ALL');
                setSelectedOutcome('ALL');
                setSelectedYear('ALL');
              }}
              className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 hover:bg-slate-200 transition-colors font-semibold"
            >
              Clear filters
            </button>
          )}
        </div>
      </div>

      {/* Experiences List */}
      {loading ? (
        <LoadingSpinner label="Fetching interview logs..." className="py-20" />
      ) : experiences.length === 0 ? (
        <EmptyState
          title="No interview experiences match your filters"
          description="Try broadening your search query or contribute the first experience for this company."
          action={
            <Link to="/contribute">
              <Button variant="primary" size="sm">
                Submit Experience
              </Button>
            </Link>
          }
        />
      ) : (
        <div className="space-y-4">
          {experiences.map((exp) => (
            <ExperienceCard
              key={exp.id}
              experience={exp}
              company={companiesBySlug.get(exp.companySlug)}
            />
          ))}
        </div>
      )}
      </div>
    </div>
  );
};
