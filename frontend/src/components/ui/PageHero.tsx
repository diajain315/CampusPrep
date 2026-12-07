import React from 'react';
import { Breadcrumbs, BreadcrumbItem } from '@/components/ui/Breadcrumbs';

interface PageHeroProps {
  title: string;
  subtitle: string;
  imageSrc: string;
  imageAlt: string;
  eyebrow?: string;
  breadcrumbs?: BreadcrumbItem[];
  action?: React.ReactNode;
}

export const PageHero: React.FC<PageHeroProps> = ({
  title,
  subtitle,
  imageSrc,
  imageAlt,
  eyebrow = 'Dhirubhai Ambani University',
  breadcrumbs,
  action,
}) => {
  return (
    <section className="relative overflow-hidden bg-navy-950 border-b border-slate-200">
      <img
        src={imageSrc}
        alt={imageAlt}
        className="absolute inset-0 w-full h-full object-cover object-center"
      />
      <div
        aria-hidden="true"
        className="absolute inset-0"
        style={{
          background:
            'linear-gradient(95deg, rgba(6, 18, 30, 0.92) 0%, rgba(15, 41, 66, 0.84) 55%, rgba(15, 41, 66, 0.72) 100%)',
        }}
      />

      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-7 sm:py-10 space-y-3">
        {breadcrumbs && breadcrumbs.length > 0 && (
          <div className="[&_a]:text-slate-300 [&_a:hover]:text-white [&_span]:text-white [&_svg]:text-slate-400">
            <Breadcrumbs items={breadcrumbs} />
          </div>
        )}

        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div className="space-y-1.5 max-w-2xl">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
              {eyebrow}
            </p>
            <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
              {title}
            </h1>
            <p className="text-xs sm:text-sm text-slate-100 leading-relaxed">
              {subtitle}
            </p>
          </div>
          {action && <div className="shrink-0 w-full sm:w-auto">{action}</div>}
        </div>
      </div>
    </section>
  );
};
