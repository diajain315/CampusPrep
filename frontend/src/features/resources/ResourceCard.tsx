import React, { useEffect, useState } from 'react';
import {
  ExternalLink,
  Bookmark,
  BookmarkCheck,
  Code2,
  Map,
  FileText,
  HelpCircle,
  GraduationCap,
  Globe,
} from 'lucide-react';
import { PreparationResource } from '@/types';
import { Badge } from '@/components/ui/Badge';
import { apiClient } from '@/lib/api/client';
import { useAuth } from '@/context/AuthContext';

export interface ResourceCardProps {
  resource: PreparationResource;
  initialBookmarked?: boolean;
}

const TOPIC_ICON: Record<string, React.ReactNode> = {
  CODING_SHEET: <Code2 className="w-3 h-3" />,
  ROADMAP: <Map className="w-3 h-3" />,
  CHEATSHEET: <FileText className="w-3 h-3" />,
  INTERVIEW_QUESTIONS: <HelpCircle className="w-3 h-3" />,
  EXTERNAL_COURSE: <GraduationCap className="w-3 h-3" />,
};

const getHostLabel = (rawUrl: string): string | null => {
  try {
    return new URL(rawUrl).hostname.replace(/^www\./i, '');
  } catch {
    return null;
  }
};

export const ResourceCard: React.FC<ResourceCardProps> = ({
  resource,
  initialBookmarked = false,
}) => {
  const { role } = useAuth();
  const [isBookmarked, setIsBookmarked] = useState(initialBookmarked);
  const [isToggling, setIsToggling] = useState(false);

  useEffect(() => {
    setIsBookmarked(initialBookmarked);
  }, [initialBookmarked]);

  const handleBookmarkToggle = async () => {
    if (role === 'PUBLIC_VISITOR') {
      alert('Sign in with your DAU Google account to save bookmarks.');
      return;
    }
    setIsToggling(true);
    try {
      const res = await apiClient.toggleBookmark({
        contentType: 'RESOURCE',
        objectId: resource.id,
        title: resource.title,
        subtitle: resource.topic,
        link: resource.url,
      });
      setIsBookmarked(res.bookmarked);
    } finally {
      setIsToggling(false);
    }
  };

  const hostLabel = getHostLabel(resource.url);
  const topicIcon = TOPIC_ICON[resource.topic] ?? <FileText className="w-3 h-3" />;

  return (
    <div className="cp-card p-5 flex flex-col justify-between hover:border-brand-300/90 hover:shadow-md transition-all group">
      <div>
        <div className="flex items-start justify-between gap-3 mb-3">
          <Badge variant="brand" size="sm" className="inline-flex items-center gap-1.5">
            {topicIcon}
            <span>{resource.topic.replace(/_/g, ' ')}</span>
          </Badge>
          <button
            type="button"
            onClick={handleBookmarkToggle}
            disabled={isToggling}
            aria-label={isBookmarked ? 'Remove bookmark' : 'Bookmark resource'}
            className={`p-1.5 rounded-lg border transition-colors ${
              isBookmarked
                ? 'bg-amber-50 border-amber-200 text-amber-600'
                : 'bg-white border-slate-200 text-slate-400 hover:text-slate-700 hover:bg-slate-50'
            }`}
            title={isBookmarked ? 'Bookmarked in Workspace' : 'Save to Personal Workspace'}
          >
            {isBookmarked ? <BookmarkCheck className="w-4 h-4" /> : <Bookmark className="w-4 h-4" />}
          </button>
        </div>

        <h3 className="text-sm sm:text-base font-bold text-slate-900 group-hover:text-brand-700 transition-colors mb-2 line-clamp-2">
          {resource.title}
        </h3>

        <p title={resource.description} className="text-xs text-slate-600 line-clamp-2 mb-4 leading-relaxed min-h-[2.25rem]">
          {resource.description}
        </p>

        {resource.tags && resource.tags.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mb-4">
            {resource.tags.slice(0, 3).map((tag, idx) => (
              <span
                key={idx}
                className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200/60"
              >
                #{tag}
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
        <div className="min-w-0 space-y-0.5">
          <div className="text-[11px] font-mono text-slate-700 font-medium truncate">
            {resource.author.stablePseudonym}
          </div>
          {hostLabel && (
            <div className="text-[11px] text-slate-400 inline-flex items-center gap-1 truncate max-w-full">
              <Globe className="w-3 h-3 shrink-0" />
              <span className="truncate">{hostLabel}</span>
            </div>
          )}
        </div>

        <a
          href={resource.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-800 bg-brand-50 hover:bg-brand-100 px-3 py-1.5 rounded-lg border border-brand-200/60 transition-colors shrink-0"
        >
          <span>Open Resource</span>
          <ExternalLink className="w-3 h-3" />
        </a>
      </div>
    </div>
  );
};
