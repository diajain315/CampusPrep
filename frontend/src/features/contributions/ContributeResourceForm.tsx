import React, { useState } from 'react';
import { CheckCircle2, ArrowRight, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { apiClient } from '@/lib/api/client';
import { useAuth } from '@/context/AuthContext';

export const ContributeResourceForm: React.FC = () => {
  const { currentUser } = useAuth();
  const [title, setTitle] = useState('');
  const [url, setUrl] = useState('');
  const [topic, setTopic] = useState('CODING_SHEET');
  const [description, setDescription] = useState('');
  const [tagsInput, setTagsInput] = useState('');

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const isVerified = Boolean(currentUser?.is_verified_contributor);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isVerified) {
      setErrorMsg('Sign in with a verified @dau.ac.in account to share a resource.');
      return;
    }
    if (!title.trim() || !url.trim() || !description.trim()) return;

    setIsSubmitting(true);
    setErrorMsg('');
    try {
      await apiClient.submitPreparationResource({
        title: title.trim(),
        url: url.trim(),
        topic,
        description: description.trim(),
        author: {
          stablePseudonym: currentUser?.stablePseudonym || 'FalconCoder_87',
          affiliationLabel: 'Institution-verified email',
        },
        tags: tagsInput
          .split(',')
          .map((t: string) => t.trim())
          .filter(Boolean),
      });
      setTitle('');
      setUrl('');
      setDescription('');
      setTagsInput('');
      setSubmitted(true);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Unable to submit preparation resource.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <div className="cp-card p-10 text-center max-w-lg mx-auto space-y-4">
        <div className="w-14 h-14 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center mx-auto">
          <CheckCircle2 className="w-8 h-8" />
        </div>
        <h3 className="text-xl font-bold text-slate-900">Resource Submitted</h3>
        <p className="text-xs text-slate-600 leading-relaxed">
          Your preparation resource has been queued for moderator review (Status: <code>PENDING</code>). Once approved, it will appear in the Resources repository.
        </p>
        <div className="pt-2">
          <Button variant="primary" onClick={() => setSubmitted(false)}>
            Share Another Resource
          </Button>
        </div>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {errorMsg && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}
      <div>
        <label className="block text-xs font-semibold text-slate-700 mb-1">
          Resource Title
        </label>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="e.g. Operating Systems Paging & Virtual Memory Handbook"
          required
          className="cp-input text-xs sm:text-sm"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Resource Category
          </label>
          <select
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            className="cp-select text-xs font-medium"
            required
          >
            <option value="CODING_SHEET">Coding Sheet</option>
            <option value="ROADMAP">Roadmap</option>
            <option value="CHEATSHEET">Cheatsheet</option>
            <option value="INTERVIEW_QUESTIONS">Interview Questions</option>
            <option value="EXTERNAL_COURSE">External Course</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            External URL Link
          </label>
          <input
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://github.com/... or https://drive.google.com/..."
            required
            className="cp-input text-xs sm:text-sm"
          />
        </div>
      </div>

      <div>
        <label className="block text-xs font-semibold text-slate-700 mb-1">
          Description & Summary of Contents
        </label>
        <textarea
          rows={3}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="What specific placement topics, problems, or cheat sheets does this cover?"
          required
          className="cp-input text-xs sm:text-sm"
        />
      </div>

      <div>
        <label className="block text-xs font-semibold text-slate-700 mb-1">
          Search Tags (Comma Separated)
        </label>
        <input
          type="text"
          value={tagsInput}
          onChange={(e) => setTagsInput(e.target.value)}
          placeholder="e.g. LeetCode, Virtual Memory, Linux, Thread Safety"
          className="cp-input text-xs"
        />
      </div>

      <div className="flex justify-end pt-3">
        <Button
          type="submit"
          variant="primary"
          isLoading={isSubmitting}
          rightIcon={<ArrowRight className="w-4 h-4" />}
        >
          Publish Preparation Resource
        </Button>
      </div>
    </form>
  );
};
