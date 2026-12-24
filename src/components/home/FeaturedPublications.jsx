import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { publications } from '@/lib/publications-data';
import { Download, ArrowRight, BookOpen } from 'lucide-react';
import FeaturedCarousel from '@/components/home/FeaturedCarousel';

export default function FeaturedPublications() {
  const latest = [...publications].sort((a, b) => b.year - a.year).slice(0, 3);

  return (
    <FeaturedCarousel
      eyebrow="Recent Research"
      title={<>Latest <span className="text-gold">Publications</span></>}
      items={latest}
      dotLabel="publication"
      className="section-py"
      renderSlide={pub => (
        <div className="flex flex-col md:flex-row items-center gap-8 md:gap-12 bg-white/5 border border-white/10 rounded-2xl p-6 md:p-10">
          <motion.div
            initial={{ rotateY: 90 }}
            animate={{ rotateY: 0 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className="relative shrink-0"
          >
            <div className="w-48 h-48 md:w-64 md:h-64 rounded-2xl overflow-hidden shadow-2xl border-4 border-gold/30 bg-navy/80 flex items-center justify-center">
              <BookOpen className="w-20 h-20 text-gold/80" />
            </div>
            <div className="absolute -inset-3 rounded-2xl border-2 border-gold/20 animate-pulse" />
          </motion.div>
          <div className="text-center md:text-left flex-1 min-w-0">
            <motion.span
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="inline-block text-xs font-semibold uppercase tracking-[0.2em] text-gold/80 mb-2"
            >
              {pub.tag} · {pub.year}
            </motion.span>
            <motion.h3
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
              className="font-display font-extrabold text-2xl md:text-3xl lg:text-4xl text-white mb-3 leading-tight"
            >
              {pub.title}
            </motion.h3>
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.5 }}
              className="text-white/80 text-sm md:text-base mb-1"
            >
              {pub.authors}
            </motion.p>
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.55 }}
              className="text-white/60 text-base md:text-lg italic mb-3"
            >
              {pub.journal}{pub.volume ? `, ${pub.volume}` : ''}{pub.pages ? `, pp. ${pub.pages}` : ''}
            </motion.p>
            <div className="flex flex-wrap items-center justify-center md:justify-start gap-3">
              {pub.doi && (
                <a
                  href={`https://doi.org/${pub.doi}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-gold hover:underline hover-scale"
                >
                  DOI: {pub.doi}
                </a>
              )}
              {pub.download && (
                <a
                  href={pub.download}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 bg-gold/10 text-gold rounded-md hover:bg-gold/20 transition-colors hover-scale"
                >
                  <Download className="w-3.5 h-3.5" /> Download PDF
                </a>
              )}
            </div>
          </div>
        </div>
      )}
      footer={
        <Link to="/publications" className="inline-flex items-center gap-2 text-gold hover:underline font-medium hover-scale">
          View All Publications <ArrowRight className="w-4 h-4" />
        </Link>
      }
    />
  );
}
