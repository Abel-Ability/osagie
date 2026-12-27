import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { galleryImages } from '@/lib/publications-data';
import { fetchCmsGallery, useSiteContent, normalizeGalleryImage } from '@/lib/cms-client';
import { DEFAULT_HOME_FEATURED_GALLERY } from '@/lib/site-content-defaults';
import { ArrowRight } from 'lucide-react';
import FeaturedCarousel from '@/components/home/FeaturedCarousel';

export default function FeaturedGallery() {
  const [images, setImages] = useState(galleryImages.map(normalizeGalleryImage));
  const { data: content } = useSiteContent('home', 'featured-gallery');
  const heading = content.heading || DEFAULT_HOME_FEATURED_GALLERY.heading;
  const headingWords = heading.trim().split(/\s+/);
  const lastWord = headingWords.pop();

  useEffect(() => {
    let active = true;
    fetchCmsGallery().then(items => {
      if (active && items.length > 0) setImages(items);
    });
    return () => { active = false; };
  }, []);

  // Featured rows win; otherwise show every active map.
  const chosen = images.filter(img => img.featured);
  const featured = chosen.length ? chosen : images;

  return (
    <FeaturedCarousel
      eyebrow={content.eyebrow || DEFAULT_HOME_FEATURED_GALLERY.eyebrow}
      title={<>{headingWords.join(' ')} <span className="text-gold">{lastWord}</span></>}
      items={featured}
      className="py-8 md:py-10"
      contentClassName="max-w-2xl"
      dotLabel="map"
      headerClassName="mb-6"
      dotsClassName="mt-4"
      footerClassName="mt-4"
      renderSlide={img => (
        <div className="flex flex-col items-center text-center bg-card border border-border rounded-2xl py-3 px-1 sm:py-4 sm:px-1">
            <div className="relative inline-block max-w-full">
            <div className="rounded-2xl overflow-hidden shadow-2xl border-4 border-gold/30 bg-muted">
              <img
                src={img.src}
                alt={img.title}
                className="block w-auto h-auto max-w-[min(540px,calc(100vw-3.5rem))] max-h-[min(540px,70vh)]"
                referrerPolicy="no-referrer"
                loading="lazy"
              />
            </div>
            <div className="absolute -inset-2 rounded-2xl border-2 border-gold/20 animate-pulse pointer-events-none" />
          </div>
          <div className="mt-4 w-full">
            <span className="inline-block text-[10px] sm:text-xs font-semibold uppercase tracking-[0.2em] text-gold/80 mb-1">
              {img.category}
            </span>
            <h3 className="font-display font-bold text-lg md:text-xl text-foreground leading-snug mb-1">
              {img.title}
            </h3>
            <p className="text-xs md:text-sm text-muted-foreground">
              {img.subcategory}
            </p>
          </div>
        </div>
      )}
      footer={
        <Link to="/gallery" className="inline-flex items-center gap-2 text-sm text-gold hover:underline font-medium hover-scale">
          Explore Full Gallery <ArrowRight className="w-4 h-4" />
        </Link>
      }
    />
  );
}
