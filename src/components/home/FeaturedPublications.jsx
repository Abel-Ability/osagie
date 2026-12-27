import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import { publications } from '@/lib/publications-data';
import { fetchCmsPublications, useSiteContent } from '@/lib/cms-client';
import { DEFAULT_HOME_FEATURED_PUBLICATIONS } from '@/lib/site-content-defaults';
import { Download, ArrowRight } from 'lucide-react';
import { doiUrl } from '@/lib/publication-utils';

const stepVariants = {
  enter: { y: 48, opacity: 0 },
  center: { y: 0, opacity: 1 },
  exit: { y: -48, opacity: 0 },
};

const STEP_INTERVAL = 5500;

const sortByNewest = list => [...list].sort((a, b) => (b.year || 0) - (a.year || 0));

export default function FeaturedPublications() {
  const [items, setItems] = useState(() => sortByNewest(publications));
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const { data: content } = useSiteContent('home', 'featured-publications');
  const heading = content.heading || DEFAULT_HOME_FEATURED_PUBLICATIONS.heading;
  const headingWords = heading.trim().split(/\s+/);
  const lastWord = headingWords.pop();

  useEffect(() => {
    let active = true;
    fetchCmsPublications()
      .then(list => {
        if (!active || list.length === 0) return;
        // Featured rows win; otherwise show the newest papers.
        const featured = list.filter(p => p.featured);
        setItems(sortByNewest(featured.length ? featured : list));
      })
      .catch(() => {});
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (paused || items.length < 2) return undefined;
    const timer = setInterval(() => {
      setIndex(prev => (prev + 1) % items.length);
    }, STEP_INTERVAL);
    return () => clearInterval(timer);
  }, [items.length, paused, index]);

  const pub = items[index];

  return (
    <section className="bg-background overflow-hidden !py-5 md:!py-6">
      <div className="max-w-[1400px] mx-auto px-6 md:px-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="text-center mb-4"
        >
          <span className="inline-block text-xs font-semibold uppercase tracking-[0.2em] text-gold mb-4">
            {content.eyebrow || DEFAULT_HOME_FEATURED_PUBLICATIONS.eyebrow}
          </span>
          <h2 className="font-display font-extrabold text-3xl md:text-4xl lg:text-5xl text-foreground leading-tight">
            {headingWords.join(' ')} <span className="text-gold">{lastWord}</span>
          </h2>
        </motion.div>

        <div
          className="relative mx-auto max-w-2xl"
          onMouseEnter={() => setPaused(true)}
          onMouseLeave={() => setPaused(false)}
          onFocus={() => setPaused(true)}
          onBlur={e => {
            if (!e.currentTarget.contains(e.relatedTarget)) setPaused(false);
          }}
        >
          <div className="relative w-full overflow-hidden">
            <AnimatePresence mode="wait" custom={index}>
              <motion.div
                key={`${pub?.id ?? index}-${index}`}
                variants={stepVariants}
                initial="enter"
                animate="center"
                exit="exit"
                transition={{ duration: 0.9, ease: 'easeInOut' }}
                className="w-full"
              >
                <div className="text-left bg-card border border-border rounded-2xl px-5 py-4 sm:px-8 sm:py-5">
                  <div className="flex items-start justify-between gap-4 mb-2">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-sm sm:text-base text-gold">
                        {pub?.year}
                      </span>
                      <span className="text-[10px] sm:text-xs font-semibold uppercase tracking-[0.2em] text-gold/80">
                        {pub?.tag}
                      </span>
                    </div>
                    <span className="font-bold text-sm sm:text-base text-gold tabular-nums">
                      {String(index + 1).padStart(2, '0')}
                    </span>
                  </div>
                  <h3 className="font-display font-bold text-lg md:text-2xl text-foreground mb-2 leading-snug">
                    {pub?.doi ? (
                      <a
                        href={doiUrl(pub.doi)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="hover:text-gold hover:underline transition-colors hover-scale"
                      >
                        {pub?.title}
                      </a>
                    ) : (
                      pub?.title
                    )}
                  </h3>
                  <p className="text-muted-foreground text-xs md:text-[13px] mb-0.5">
                    {pub?.authors}
                  </p>
                  <p className="text-muted-foreground text-xs md:text-sm italic mb-2.5">
                    {pub?.journal}{pub?.volume ? `, ${pub?.volume}` : ''}{pub?.pages ? `, pp. ${pub?.pages}` : ''}
                  </p>
                  <div className="flex flex-wrap items-center gap-3">
                    {pub?.download && (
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
              </motion.div>
            </AnimatePresence>
          </div>

          <div className="text-center mt-4">
            <Link to="/publications" className="inline-flex items-center gap-2 text-sm text-gold hover:underline font-medium hover-scale">
              View All Publications <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
