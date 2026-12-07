import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Company, Difficulty } from '@/types';
import { apiClient } from '@/lib/api/client';
import { CompanyCard } from '@/features/companies/CompanyCard';
import { CompanyFilters } from '@/features/companies/CompanyFilters';
import { ProposeCompanyModal } from '@/features/contributions/ProposeCompanyModal';
import { PageHero } from '@/components/ui/PageHero';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { useAuth } from '@/context/AuthContext';

export const CompaniesPage: React.FC = () => {
  const { currentUser } = useAuth();
  const canProposeCompany = Boolean(currentUser?.is_verified_contributor);
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQuery = searchParams.get('search') || '';

  const [companies, setCompanies] = useState<Company[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState(initialQuery);
  const [selectedIndustry, setSelectedIndustry] = useState('ALL');
  const [selectedDifficulty, setSelectedDifficulty] = useState('ALL');
  const [sortBy, setSortBy] = useState('DRIVES_DESC');
  const [isProposeModalOpen, setIsProposeModalOpen] = useState(false);

  useEffect(() => {
    const fetchCompanies = async () => {
      setLoading(true);
      try {
        const data = await apiClient.getCompanies();
        setCompanies(data);
      } finally {
        setLoading(false);
      }
    };
    fetchCompanies();
  }, []);

  // Sync search input to URL query params
  const handleSearchChange = (q: string) => {
    setSearchQuery(q);
    if (q) {
      setSearchParams({ search: q });
    } else {
      setSearchParams({});
    }
  };

  // Distinct industries
  const industries: string[] = Array.from(new Set(companies.map((c) => c.industry))).sort();

  // Filter and sort logic
  const filteredCompanies = companies
    .filter((comp) => {
      if (searchQuery) {
        const q = searchQuery.toLowerCase().trim();
        const matchesName = comp.name.toLowerCase().includes(q);
        const matchesInd = comp.industry.toLowerCase().includes(q);
        const matchesOverview = comp.overview.toLowerCase().includes(q);
        if (!matchesName && !matchesInd && !matchesOverview) return false;
      }
      if (selectedIndustry !== 'ALL' && comp.industry !== selectedIndustry) {
        return false;
      }
      if (selectedDifficulty !== 'ALL' && comp.averageInterviewDifficulty !== selectedDifficulty) {
        return false;
      }
      return true;
    })
    .sort((a, b) => {
      if (sortBy === 'DRIVES_DESC') return b.totalHistoricalDrives - a.totalHistoricalDrives;
      if (sortBy === 'NAME_ASC') return a.name.localeCompare(b.name);
      if (sortBy === 'RATING_DESC') return (b.alumniOverallRating || 0) - (a.alumniOverallRating || 0);
      if (sortBy === 'DIFFICULTY_DESC') {
        const diffRank: Record<Difficulty, number> = { HARD: 3, MEDIUM: 2, EASY: 1 };
        return diffRank[b.averageInterviewDifficulty] - diffRank[a.averageInterviewDifficulty];
      }
      return 0;
    });

  return (
    <div className="pb-12 space-y-6">
      <PageHero
        title="Recruiting Companies Directory"
        subtitle="Historical Campus Drive partners at Dhirubhai Ambani University (DAU)."
        imageSrc="/images/corporate-atrium.jpg"
        imageAlt="Modern corporate campus atrium"
        breadcrumbs={[{ label: 'Companies Directory' }]}
        action={
          canProposeCompany ? (
            <Button
              variant="secondary"
              size="sm"
              className="w-full sm:w-auto"
              onClick={() => setIsProposeModalOpen(true)}
            >
              + Propose New Company
            </Button>
          ) : undefined
        }
      />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 pb-12 space-y-5">

      {/* Filter and Search Bar */}
      <CompanyFilters
        searchQuery={searchQuery}
        onSearchChange={handleSearchChange}
        selectedIndustry={selectedIndustry}
        onIndustryChange={setSelectedIndustry}
        selectedDifficulty={selectedDifficulty}
        onDifficultyChange={setSelectedDifficulty}
        sortBy={sortBy}
        onSortChange={setSortBy}
        industries={industries}
      />

      {/* Results Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 font-medium px-1">
        <span>
          Showing <strong className="text-slate-800">{filteredCompanies.length}</strong> of{' '}
          <strong className="text-slate-800">{companies.length}</strong> companies
        </span>
        {(searchQuery || selectedIndustry !== 'ALL' || selectedDifficulty !== 'ALL') && (
          <button
            type="button"
            onClick={() => {
              setSearchQuery('');
              setSelectedIndustry('ALL');
              setSelectedDifficulty('ALL');
              setSearchParams({});
            }}
            className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 hover:bg-slate-200 transition-colors font-semibold"
          >
            Clear filters
          </button>
        )}
      </div>

      {/* Company Grid */}
      {loading ? (
        <LoadingSpinner label="Fetching company records..." className="py-20" />
      ) : filteredCompanies.length === 0 ? (
        <EmptyState
          title="No companies found"
          description={
            canProposeCompany
              ? "We couldn't find any companies matching your search filters. Try adjusting your query or propose a new company."
              : "We couldn't find any companies matching your search filters. Try adjusting your query or clearing active filters."
          }
          action={
            canProposeCompany ? (
              <Button variant="secondary" size="sm" onClick={() => setIsProposeModalOpen(true)}>
                Propose This Company
              </Button>
            ) : undefined
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredCompanies.map((company) => (
            <CompanyCard key={company.id} company={company} />
          ))}
        </div>
      )}

      {/* Propose Company Modal */}
      <ProposeCompanyModal
        isOpen={isProposeModalOpen}
        onClose={() => setIsProposeModalOpen(false)}
      />
      </div>
    </div>
  );
};
