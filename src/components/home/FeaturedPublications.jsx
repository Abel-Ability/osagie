import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import { publications } from '@/lib/publications-data';
import { fetchCmsPublications } from '@/lib/cms-client';
import { Download, ArrowRight } from 'lucide-react';

const stepVariants = {
  enter: { y: 48, opacity: 0 },
  center: { y: 0, opacity: 1 },
  exit: { y: -48, opacity: 0 },
};

const STEP_INTERVAL = 5500;

export default function FeaturedPublications() {
  const [items, setItems] = useState(() => [...publications].sort((a, b) => b.year - a.year));
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    let active = true;
    fetchCmsPublications()
      .then(list => {
        if (active && list.length > 0) setItems(list);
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
            Recent Research
          </span>
          <h2 className="font-display font-extrabold text-3xl md:text-4xl lg:text-5xl text-foreground leading-tight">
            Featured <span className="text-gold">Publications</span>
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
                <div className="text-center bg-card border border-border rounded-2xl px-5 py-4 sm:px-8 sm:py-5">
                  <span className="inline-block text-[10px] sm:text-xs font-semibold uppercase tracking-[0.2em] text-gold/80 mb-1.5">
                    {pub?.tag} · {pub?.year}
                  </span>
                  <h3 className="font-display font-bold text-lg md:text-2xl text-foreground mb-2 leading-snug">
                    {pub?.title}
                  </h3>
                  <p className="text-muted-foreground text-xs md:text-[13px] mb-0.5">
                    {pub?.authors}
                  </p>
                  <p className="text-muted-foreground text-xs md:text-sm italic mb-2.5">
                    {pub?.journal}{pub?.volume ? `, ${pub?.volume}` : ''}{pub?.pages ? `, pp. ${pub?.pages}` : ''}
                  </p>
                  <div className="flex flex-wrap items-center justify-center gap-3">
                    {pub?.doi && (
                      <a
                        href={`https://doi.org/${pub.doi}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-[11px] md:text-xs text-gold hover:underline hover-scale"
                      >
                        DOI: {pub.doi}
                      </a>
                    )}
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
