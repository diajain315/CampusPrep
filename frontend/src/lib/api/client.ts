/**
 * Central API Client Boundary for Campus Placement Intelligence Platform.
 * Connects directly to the Django REST backend (/api/v1/*) using session cookies & CSRF.
 */
import {
  Company,
  CampusDrive,
  InterviewExperience,
  CompanyReview,
  PreparationResource,
  PreparationTask,
  Bookmark,
  ContentRevision,
  ContentReport,
} from '@/types';

const getCsrfToken = (): string => {
  if (typeof document === 'undefined') return '';
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
};

async function apiFetch<T>(url: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  if (options.method && options.method !== 'GET') {
    headers['X-CSRFToken'] = getCsrfToken();
  }
  const res = await fetch(url, {
    credentials: 'include',
    ...options,
    headers,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: `HTTP ${res.status}` }));
    throw new Error(err.error || `Request failed (${res.status})`);
  }
  return res.json();
}

export const apiClient = {
  // Companies
  getCompanies: async (query?: string, industry?: string): Promise<Company[]> => {
    const params = new URLSearchParams();
    if (query) params.set('search', query);
    if (industry && industry !== 'ALL') params.set('industry', industry);
    const qs = params.toString();
    const data = await apiFetch<{ companies: Company[] }>(`/api/v1/companies/${qs ? `?${qs}` : ''}`);
    return data.companies;
  },

  getCompanyBySlug: async (slug: string): Promise<Company | null> => {
    try {
      const data = await apiFetch<{ company: Company }>(`/api/v1/companies/${encodeURIComponent(slug)}/`);
      return data.company;
    } catch {
      return null;
    }
  },

  proposeCompany: async (payload: {
    name: string;
    industry: string;
    website?: string;
    justification?: string;
  }): Promise<{ id: string; name: string; industry: string; website: string; proposalStatus: string }> => {
    return apiFetch('/api/v1/companies/proposals/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // Drives
  getDrivesByCompany: async (companySlug: string): Promise<CampusDrive[]> => {
    const data = await apiFetch<{ drives: CampusDrive[] }>(`/api/v1/companies/${encodeURIComponent(companySlug)}/`);
    return data.drives;
  },

  getAllDrives: async (): Promise<CampusDrive[]> => {
    return [];
  },

  // Interview Experiences
  getInterviewExperiences: async (filters?: {
    companySlug?: string;
    recruitmentYear?: number;
    candidateOutcome?: string;
    searchQuery?: string;
  }): Promise<InterviewExperience[]> => {
    const params = new URLSearchParams();
    if (filters?.companySlug && filters.companySlug !== 'ALL') params.set('companySlug', filters.companySlug);
    if (filters?.candidateOutcome && filters.candidateOutcome !== 'ALL') {
      params.set('candidateOutcome', filters.candidateOutcome);
    }
    if (filters?.recruitmentYear) params.set('recruitmentYear', String(filters.recruitmentYear));
    if (filters?.searchQuery?.trim()) params.set('searchQuery', filters.searchQuery.trim());
    const qs = params.toString();
    const data = await apiFetch<{ experiences: InterviewExperience[] }>(`/api/v1/experiences/${qs ? `?${qs}` : ''}`);
    return data.experiences;
  },

  submitInterviewExperience: async (
    payload: Omit<InterviewExperience, 'id' | 'status' | 'upvotesCount'> & {
      participationConfirmed?: boolean;
      overallFeedback?: string;
      preparationAdvice?: string;
    }
  ): Promise<InterviewExperience> => {
    return apiFetch<InterviewExperience>('/api/v1/experiences/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // Reviews
  getCompanyReviews: async (companyId?: string): Promise<CompanyReview[]> => {
    const qs = companyId ? `?companyId=${encodeURIComponent(companyId)}` : '';
    const data = await apiFetch<{ reviews: CompanyReview[] }>(`/api/v1/reviews/${qs}`);
    return data.reviews;
  },

  submitCompanyReview: async (payload: Omit<CompanyReview, 'id' | 'status'>): Promise<CompanyReview> => {
    return apiFetch<CompanyReview>('/api/v1/reviews/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // Preparation Resources
  getResources: async (topic?: string, search?: string): Promise<PreparationResource[]> => {
    const params = new URLSearchParams();
    if (topic && topic !== 'ALL') params.set('topic', topic);
    if (search) params.set('search', search);
    const qs = params.toString();
    const data = await apiFetch<{ resources: PreparationResource[] }>(`/api/v1/resources/${qs ? `?${qs}` : ''}`);
    return data.resources;
  },

  submitPreparationResource: async (payload: Omit<PreparationResource, 'id' | 'status'>): Promise<PreparationResource> => {
    return apiFetch<PreparationResource>('/api/v1/resources/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // Personal Workspace
  getWorkspaceTasks: async (): Promise<PreparationTask[]> => {
    const data = await apiFetch<{ tasks: PreparationTask[] }>('/api/v1/workspace/');
    return data.tasks;
  },

  toggleTaskCompletion: async (taskId: string): Promise<PreparationTask | null> => {
    return apiFetch<PreparationTask>(`/api/v1/workspace/tasks/${encodeURIComponent(taskId)}/`, {
      method: 'PATCH',
    });
  },

  updatePreparationTask: async (
    taskId: string,
    patch: Partial<{
      isCompleted: boolean;
      isImportant: boolean;
      reminderEnabled: boolean;
      targetDate: string | null;
      title: string;
      companyName: string;
      category: PreparationTask['category'];
    }>
  ): Promise<PreparationTask> => {
    return apiFetch<PreparationTask>(`/api/v1/workspace/tasks/${encodeURIComponent(taskId)}/`, {
      method: 'PATCH',
      body: JSON.stringify(patch),
    });
  },

  createPreparationTask: async (task: {
    title: string;
    targetDate?: string;
    companyName?: string;
    category?: PreparationTask['category'];
    isImportant?: boolean;
    reminderEnabled?: boolean;
  }): Promise<PreparationTask> => {
    return apiFetch<PreparationTask>('/api/v1/workspace/tasks/', {
      method: 'POST',
      body: JSON.stringify(task),
    });
  },

  sendWorkspaceReminder: async (taskId?: string): Promise<{
    sent: boolean;
    count: number;
    recipient?: string;
    deliveryMode?: 'smtp' | 'console';
    remindedAt?: string;
    message?: string;
  }> => {
    return apiFetch('/api/v1/workspace/reminders/send/', {
      method: 'POST',
      body: JSON.stringify(taskId ? { taskId } : {}),
    });
  },

  deletePreparationTask: async (taskId: string): Promise<boolean> => {
    await apiFetch(`/api/v1/workspace/tasks/${encodeURIComponent(taskId)}/`, { method: 'DELETE' });
    return true;
  },

  getBookmarks: async (): Promise<Bookmark[]> => {
    const data = await apiFetch<{ bookmarks: Bookmark[] }>('/api/v1/workspace/');
    return data.bookmarks;
  },

  toggleBookmark: async (bookmark: Omit<Bookmark, 'id' | 'createdAt' | 'userId'>): Promise<{ bookmarked: boolean }> => {
    return apiFetch<{ bookmarked: boolean }>('/api/v1/workspace/bookmarks/toggle/', {
      method: 'POST',
      body: JSON.stringify(bookmark),
    });
  },

  isBookmarked: async (contentType: Bookmark['contentType'], objectId: string): Promise<boolean> => {
    try {
      const bookmarks = await apiClient.getBookmarks();
      return bookmarks.some((b) => b.contentType === contentType && b.objectId === objectId);
    } catch {
      return false;
    }
  },

  // Moderation
  getModerationRevisions: async (): Promise<ContentRevision[]> => {
    const data = await apiFetch<{ revisions: ContentRevision[] }>('/api/v1/moderation/revisions/');
    return data.revisions;
  },

  getModerationReports: async (): Promise<ContentReport[]> => {
    const data = await apiFetch<{ reports: ContentReport[] }>('/api/v1/moderation/reports/');
    return data.reports;
  },

  submitContentReport: async (report: Omit<ContentReport, 'id' | 'status' | 'createdAt'>): Promise<ContentReport> => {
    return apiFetch<ContentReport>('/api/v1/moderation/reports/', {
      method: 'POST',
      body: JSON.stringify(report),
    });
  },

  resolveContentReport: async (reportId: string, action: 'SUPPRESS' | 'DISMISS'): Promise<boolean> => {
    await apiFetch(`/api/v1/moderation/reports/${encodeURIComponent(reportId)}/resolve/`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    });
    return true;
  },

  resolveContentRevision: async (revisionId: string, action: 'MERGE' | 'DISCARD'): Promise<boolean> => {
    await apiFetch(`/api/v1/moderation/revisions/${encodeURIComponent(revisionId)}/resolve/`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    });
    return true;
  },
};
