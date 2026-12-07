import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, ArrowRight, ShieldCheck, AlertCircle } from 'lucide-react';
import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/context/AuthContext';
import { apiClient } from '@/lib/api/client';

export interface ProposeCompanyModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const ProposeCompanyModal: React.FC<ProposeCompanyModalProps> = ({ isOpen, onClose }) => {
  const { currentUser } = useAuth();
  const isVerifiedContributor = Boolean(currentUser?.is_verified_contributor);

  const [name, setName] = useState('');
  const [industry, setIndustry] = useState('');
  const [websiteUrl, setWebsiteUrl] = useState('');
  const [justification, setJustification] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isVerifiedContributor) {
      setErrorMsg('Sign in with a verified @dau.ac.in account to propose a company.');
      return;
    }
    if (!name.trim() || !industry.trim()) return;

    setIsSubmitting(true);
    setErrorMsg('');
    try {
      await apiClient.proposeCompany({
        name: name.trim(),
        industry: industry.trim(),
        website: websiteUrl.trim(),
        justification: justification.trim(),
      });
      setSubmitted(true);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Unable to submit proposal. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleClose = () => {
    setSubmitted(false);
    setErrorMsg('');
    setName('');
    setIndustry('');
    setWebsiteUrl('');
    setJustification('');
    onClose();
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title="Propose New Recruiting Company"
      description="Proposals are reviewed by moderators to keep the company directory accurate and duplicate-free."
      maxWidth="md"
    >
      {!isVerifiedContributor ? (
        <div className="text-center py-6 space-y-3">
          <div className="w-12 h-12 rounded-full bg-brand-50 text-brand-700 flex items-center justify-center mx-auto">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-slate-900">Verified Contributor Access Required</h3>
          <p className="text-xs text-slate-600 leading-relaxed max-w-sm mx-auto">
            Only signed-in contributors with a verified <code className="bg-slate-100 px-1 rounded">@dau.ac.in</code> account can propose new companies for the directory.
          </p>
          <div className="flex justify-center gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={handleClose}>
              Close
            </Button>
            <Link to="/login" onClick={handleClose}>
              <Button type="button" variant="primary" rightIcon={<ArrowRight className="w-4 h-4" />}>
                Sign in with @dau.ac.in
              </Button>
            </Link>
          </div>
        </div>
      ) : submitted ? (
        <div className="text-center py-6 space-y-3">
          <div className="w-12 h-12 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center mx-auto">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-slate-900">Proposal Submitted</h3>
          <p className="text-xs text-slate-600 leading-relaxed max-w-sm mx-auto">
            Thank you! Your proposal for <strong className="font-semibold text-slate-800">{name}</strong> has been queued for moderator review. Once approved, it will appear in the company directory.
          </p>
          <div className="pt-2">
            <Button variant="primary" onClick={handleClose} className="w-full">
              Done
            </Button>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          {errorMsg && (
            <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{errorMsg}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Company Legal Name
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Goldman Sachs, Atlassian, D. E. Shaw"
              required
              className="cp-input text-xs sm:text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Industry / Sector
            </label>
            <input
              type="text"
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              placeholder="e.g. FinTech & High Frequency Trading"
              required
              className="cp-input text-xs"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Official Careers / Corporate URL
            </label>
            <input
              type="url"
              value={websiteUrl}
              onChange={(e) => setWebsiteUrl(e.target.value)}
              placeholder="https://www.company.com/careers"
              className="cp-input text-xs"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Justification / Context <span className="font-normal text-slate-400">(optional)</span>
            </label>
            <textarea
              value={justification}
              onChange={(e) => setJustification(e.target.value)}
              rows={2}
              placeholder="e.g. Visiting for upcoming campus placements or summer internship hiring."
              className="cp-input text-xs"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={handleClose} disabled={isSubmitting}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" disabled={isSubmitting} rightIcon={<ArrowRight className="w-4 h-4" />}>
              {isSubmitting ? 'Submitting...' : 'Submit Proposal'}
            </Button>
          </div>
        </form>
      )}
    </Modal>
  );
};
