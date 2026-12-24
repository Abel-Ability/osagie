import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { galleryImages } from '@/lib/publications-data';
import { ArrowRight } from 'lucide-react';
import FeaturedCarousel from '@/components/home/FeaturedCarousel';

export default function FeaturedGallery() {
  const featured = galleryImages.slice(0, 4);

  return (
    <FeaturedCarousel
      eyebrow="Cartography Showcase"
      title={<>Featured <span className="text-gold">Maps</span></>}
      items={featured}
      dotLabel="map"
      className="section-py"
      renderSlide={img => (
        <div className="flex flex-col md:flex-row items-center gap-8 md:gap-12 bg-white/5 border border-white/10 rounded-2xl p-6 md:p-10">
          <motion.div
            initial={{ rotateY: 90 }}
            animate={{ rotateY: 0 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className="relative shrink-0"
          >
            <div className="w-48 h-48 md:w-64 md:h-64 rounded-2xl overflow-hidden shadow-2xl border-4 border-gold/30 bg-muted">
              <img
                src={img.src}
                alt={img.title}
                className="w-full h-full object-cover"
                referrerPolicy="no-referrer"
                loading="lazy"
              />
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
              {img.category}
            </motion.span>
            <motion.h3
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
              className="font-display font-extrabold text-2xl md:text-3xl lg:text-4xl text-white mb-3 leading-tight"
            >
              {img.title}
            </motion.h3>
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.5 }}
              className="text-white/60 text-base md:text-lg"
            >
              {img.subcategory}
            </motion.p>
          </div>
        </div>
      )}
      footer={
        <Link to="/gallery" className="inline-flex items-center gap-2 text-gold hover:underline font-medium hover-scale">
          Explore Full Gallery <ArrowRight className="w-4 h-4" />
        </Link>
      }
    />
  );
}
