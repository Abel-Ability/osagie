import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { galleryImages } from '@/lib/publications-data';
import { fetchCmsGallery } from '@/lib/cms-client';
import { ArrowRight } from 'lucide-react';
import FeaturedCarousel from '@/components/home/FeaturedCarousel';

export default function FeaturedGallery() {
  const [images, setImages] = useState(galleryImages);

  useEffect(() => {
    let active = true;
    fetchCmsGallery().then(items => {
      if (active && items.length > 0) setImages(items);
    });
    return () => { active = false; };
  }, []);

  const featured = images;

  return (
    <FeaturedCarousel
      eyebrow="Cartography Showcase"
      title={<>Featured <span className="text-gold">Maps</span></>}
      items={featured}
      className="py-8 md:py-10"
      contentClassName="max-w-2xl"
      dotLabel="map"
      headerClassName="mb-6"
      dotsClassName="mt-4"
      footerClassName="mt-4"
      renderSlide={img => (
        <div className="flex flex-col items-center text-center bg-card border border-border rounded-2xl py-3 px-1 sm:py-4 sm:px-1">
            <div className="relative w-[min(432px,100%)] aspect-square sm:w-[504px] sm:h-[504px] md:w-[540px] md:h-[540px]">
            <div className="w-full h-full rounded-2xl overflow-hidden shadow-2xl border-4 border-gold/30 bg-muted">
              <img
                src={img.src}
                alt={img.title}
                className="w-full h-full object-cover"
                referrerPolicy="no-referrer"
                loading="lazy"
              />
            </div>
            <div className="absolute -inset-2 rounded-2xl border-2 border-gold/20 animate-pulse" />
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
