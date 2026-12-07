import React from 'react';
import { SearchInput } from '@/components/ui/SearchInput';

export interface ResourceFiltersProps {
  searchQuery: string;
  onSearchChange: (q: string) => void;
  selectedTopic: string;
  onTopicChange: (topic: string) => void;
  topics: string[];
}

const formatTopicLabel = (topic: string) =>
  topic
    .split('_')
    .map((word) => word.charAt(0) + word.slice(1).toLowerCase())
    .join(' ');

export const ResourceFilters: React.FC<ResourceFiltersProps> = ({
  searchQuery,
  onSearchChange,
  selectedTopic,
  onTopicChange,
  topics,
}) => {
  return (
    <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-3">
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1">
          <SearchInput
            value={searchQuery}
            onChange={onSearchChange}
            placeholder="Search resources by topic, title, or keywords..."
          />
        </div>
        <div className="w-full sm:w-60">
          <select
            aria-label="Filter by Topic"
            value={selectedTopic}
            onChange={(e) => onTopicChange(e.target.value)}
            className="cp-select text-xs font-medium"
          >
            <option value="ALL">All Subject Topics</option>
            {topics.map((top) => (
              <option key={top} value={top}>
                {formatTopicLabel(top)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Quick Topic Pills */}
      <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
        <button
          type="button"
          onClick={() => onTopicChange('ALL')}
          className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-colors ${
            selectedTopic === 'ALL'
              ? 'bg-brand-600 text-white'
              : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
          }`}
        >
          All
        </button>
        {topics.map((top) => (
          <button
            key={top}
            type="button"
            onClick={() => onTopicChange(top)}
            className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-colors ${
              selectedTopic === top
                ? 'bg-brand-600 text-white'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            {formatTopicLabel(top)}
          </button>
        ))}
      </div>
    </div>
  );
};
