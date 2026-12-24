import React, { useState, useEffect } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronLeft, ChevronRight } from 'lucide-react';

const slideVariants = {
  enter: direction => ({ x: direction > 0 ? 300 : -300, opacity: 0, scale: 0.9 }),
  center: { x: 0, opacity: 1, scale: 1 },
  exit: direction => ({ x: direction > 0 ? -300 : 300, opacity: 0, scale: 0.9 }),
};

export default function FeaturedCarousel({
  eyebrow,
  title,
  items,
  renderSlide,
  footer,
  dotLabel = 'slide',
  className = '',
  contentClassName = 'max-w-4xl',
  compact = false,
  headerClassName = '',
  dotsClassName = '',
  footerClassName = '',
}) {
  const [index, setIndex] = useState(0);
  const [direction, setDirection] = useState(1);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused || items.length < 2) return undefined;
    const timer = setInterval(() => {
      setDirection(1);
      setIndex(prev => (prev + 1) % items.length);
    }, 4000);
    return () => clearInterval(timer);
  }, [items.length, paused, index]);

  const goTo = (next, dir) => {
    setDirection(dir);
    setIndex(((next % items.length) + items.length) % items.length);
  };

  return (
    <section className={`py-16 md:py-20 bg-gradient-to-br from-navy via-navy/95 to-[hsl(var(--navy-light))] overflow-hidden ${className}`}>
      <div className="max-w-[1400px] mx-auto px-6 md:px-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className={`text-center ${compact ? 'mb-6' : 'mb-12'} ${headerClassName}`}
        >
          <span className="inline-block text-xs font-semibold uppercase tracking-[0.2em] text-gold mb-4">
            {eyebrow}
          </span>
          <h2 className="font-display font-extrabold text-3xl md:text-4xl lg:text-5xl text-white leading-tight">
            {title}
          </h2>
        </motion.div>

        <div
          className={`relative mx-auto ${contentClassName}`}
          onMouseEnter={() => setPaused(true)}
          onMouseLeave={() => setPaused(false)}
          onFocus={() => setPaused(true)}
          onBlur={e => {
            if (!e.currentTarget.contains(e.relatedTarget)) setPaused(false);
          }}
        >
          <button
            type="button"
            onClick={() => goTo(index - 1, -1)}
            className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-4 md:-translate-x-16 z-10 w-12 h-12 rounded-full bg-white/10 backdrop-blur-sm border border-white/20 flex items-center justify-center text-white hover:bg-white/20 transition-all"
            aria-label={`Previous ${dotLabel}`}
          >
            <ChevronLeft className="w-6 h-6" />
          </button>
          <button
            type="button"
            onClick={() => goTo(index + 1, 1)}
            className="absolute right-0 top-1/2 -translate-y-1/2 translate-x-4 md:translate-x-16 z-10 w-12 h-12 rounded-full bg-white/10 backdrop-blur-sm border border-white/20 flex items-center justify-center text-white hover:bg-white/20 transition-all"
            aria-label={`Next ${dotLabel}`}
          >
            <ChevronRight className="w-6 h-6" />
          </button>

          <div className="relative w-full">
            <AnimatePresence mode="wait" custom={direction}> 
              <motion.div
                key={index}
                custom={direction}
                variants={slideVariants}
                initial="enter"
                animate="center"
                exit="exit"
                transition={{ duration: 0.5, ease: 'easeInOut' }}
                className="w-full"
              >
                {renderSlide(items[index], index)}
              </motion.div>
            </AnimatePresence>
          </div>

          <div className={`flex justify-center gap-3 ${compact ? 'mt-5' : 'mt-8'} ${dotsClassName}`}>
            {items.map((item, i) => (
              <button
                key={item.id ?? i}
                type="button"
                onClick={() => goTo(i, i > index ? 1 : -1)}
                className={`h-3 rounded-full transition-all duration-300 ${i === index ? 'bg-gold w-8' : 'bg-white/30 hover:bg-white/50 w-3'}`}
                aria-label={`Go to ${dotLabel} ${i + 1}`}
              />
            ))}
          </div>

          {footer && <div className={`text-center ${compact ? 'mt-5' : 'mt-8'} ${footerClassName}`}>{footer}</div>}
        </div>
      </div>
    </section>
  );
}
