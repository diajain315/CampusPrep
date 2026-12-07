import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { PreparationResource } from '@/types';
import { apiClient } from '@/lib/api/client';
import { ResourceCard } from '@/features/resources/ResourceCard';
import { ResourceFilters } from '@/features/resources/ResourceFilters';
import { PageHero } from '@/components/ui/PageHero';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';

export const ResourcesPage: React.FC = () => {
  const [resources, setResources] = useState<PreparationResource[]>([]);
  const [bookmarkedIds, setBookmarkedIds] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTopic, setSelectedTopic] = useState('ALL');

  useEffect(() => {
    apiClient
      .getBookmarks()
      .then((bookmarks) => {
        setBookmarkedIds(
          new Set(bookmarks.filter((b) => b.contentType === 'RESOURCE').map((b) => b.objectId))
        );
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const fetchResources = async () => {
      setLoading(true);
      try {
        const data = await apiClient.getResources(
          selectedTopic !== 'ALL' ? selectedTopic : undefined,
          searchQuery || undefined
        );
        setResources(data);
      } finally {
        setLoading(false);
      }
    };

    fetchResources();
  }, [searchQuery, selectedTopic]);

  const topics = [
    'CODING_SHEET',
    'ROADMAP',
    'CHEATSHEET',
    'INTERVIEW_QUESTIONS',
    'EXTERNAL_COURSE',
  ];

  return (
    <div className="pb-12">
      <PageHero
        title="Curated Preparation Resources"
        subtitle="Community-validated DSA practice sheets, core subject cheat sheets, and system design notes."
        imageSrc="/images/resources-library.jpg"
        imageAlt="University reading room with study tables and reference books"
        breadcrumbs={[{ label: 'Preparation Resources' }]}
        action={
          <Link to="/contribute" className="block w-full sm:w-auto">
            <Button variant="primary" size="sm" className="w-full sm:w-auto">
              Share a Resource
            </Button>
          </Link>
        }
      />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 space-y-5">

      {/* Filter and Search */}
      <ResourceFilters
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        selectedTopic={selectedTopic}
        onTopicChange={setSelectedTopic}
        topics={topics}
      />

      {/* Results Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 font-medium px-1">
        <span>
          Showing <strong className="text-slate-800">{resources.length}</strong> curated resources
        </span>
        {(searchQuery || selectedTopic !== 'ALL') && (
          <button
            type="button"
            onClick={() => {
              setSearchQuery('');
              setSelectedTopic('ALL');
            }}
            className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 hover:bg-slate-200 transition-colors font-semibold"
          >
            Clear filters
          </button>
        )}
      </div>

      {/* Resources Grid */}
      {loading ? (
        <LoadingSpinner label="Fetching preparation resources..." className="py-20" />
      ) : resources.length === 0 ? (
        <EmptyState
          title="No resources found"
          description="We couldn't find any preparation resources matching your topic or search criteria."
          action={
            <Link to="/contribute">
              <Button variant="primary" size="sm">
                Share a Preparation Resource
              </Button>
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {resources.map((res) => (
            <ResourceCard
              key={res.id}
              resource={res}
              initialBookmarked={bookmarkedIds.has(res.id)}
            />
          ))}
        </div>
      )}
      </div>
    </div>
  );
};
