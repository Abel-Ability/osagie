import React from 'react';
import { Link } from 'react-router-dom';
import { publications } from '@/lib/publications-data';
import { Download, ArrowRight } from 'lucide-react';
import FeaturedCarousel from '@/components/home/FeaturedCarousel';

export default function FeaturedPublications() {
  const latest = [...publications].sort((a, b) => b.year - a.year).slice(0, 3);

  return (
    <FeaturedCarousel
      eyebrow="Recent Research"
      title={<>Latest <span className="text-gold">Publications</span></>}
      items={latest}
      dotLabel="publication"
      className="!py-5 md:!py-6"
      contentClassName="max-w-2xl"
      compact
      headerClassName="mb-4"
      dotsClassName="mt-4"
      footerClassName="mt-4"
      renderSlide={pub => (
        <div className="text-center bg-card border border-border rounded-2xl px-5 py-4 sm:px-8 sm:py-5">
          <span className="inline-block text-[10px] sm:text-xs font-semibold uppercase tracking-[0.2em] text-gold/80 mb-1.5">
            {pub.tag} · {pub.year}
          </span>
          <h3 className="font-display font-bold text-lg md:text-2xl text-foreground mb-2 leading-snug">
            {pub.title}
          </h3>
          <p className="text-muted-foreground text-xs md:text-[13px] mb-0.5">
            {pub.authors}
          </p>
          <p className="text-muted-foreground text-xs md:text-sm italic mb-2.5">
            {pub.journal}{pub.volume ? `, ${pub.volume}` : ''}{pub.pages ? `, pp. ${pub.pages}` : ''}
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3">
            {pub.doi && (
              <a
                href={`https://doi.org/${pub.doi}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-[11px] md:text-xs text-gold hover:underline hover-scale"
              >
                DOI: {pub.doi}
              </a>
            )}
            {pub.download && (
              <a
                href={pub.download}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-[11px] md:text-xs px-2.5 py-1 bg-gold/10 text-gold rounded-md hover:bg-gold/20 transition-colors hover-scale"
              >
                <Download className="w-3 h-3" /> Download PDF
              </a>
            )}
          </div>
        </div>
      )}
      footer={
        <Link to="/publications" className="inline-flex items-center gap-2 text-sm text-gold hover:underline font-medium hover-scale">
          View All Publications <ArrowRight className="w-4 h-4" />
        </Link>
      }
    />
  );
}
