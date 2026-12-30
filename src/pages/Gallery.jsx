import React, { useState, useMemo, useEffect } from 'react';
import { galleryImages } from '@/lib/publications-data';
import { fetchCmsGallery, useSiteContent, normalizeGalleryImage } from '@/lib/cms-client';
import { DEFAULT_GALLERY_PAGE } from '@/lib/site-content-defaults';
import { X, ChevronLeft, ChevronRight, Maximize2, ImageOff } from 'lucide-react';
import SectionHeading from '@/components/shared/SectionHeading';
import Sections, { Section } from '@/components/layout/Sections';

const normalizeText = (value) => String(value || '').trim().replace(/\s+/g, ' ').toLowerCase();

function distinctLabels(items, key) {
  const byKey = new Map();
  items.forEach(item => {
    const label = String(item[key] || '').trim().replace(/\s+/g, ' ');
    if (label && !byKey.has(label.toLowerCase())) byKey.set(label.toLowerCase(), label);
  });
  return ['All', ...byKey.values()];
}

function GalleryCard({ img, onClick }) {
  const [failed, setFailed] = useState(false);
  return (
    <div
      onClick={onClick}
      className="group relative rounded-xl overflow-hidden cursor-pointer card-clean transition-all duration-500 break-inside-avoid mb-3 sm:mb-4"
    >
      
      <div className="relative min-h-[120px] bg-muted">
        {failed ? (
          <div className="flex items-center justify-center min-h-[120px] py-10 text-muted-foreground">
            <ImageOff className="w-6 h-6" />
          </div>
        ) : (
          <img
            src={img.src}
            alt={img.title}
            referrerPolicy="no-referrer"
            onError={() => setFailed(true)}
            className="block w-full h-auto transition-transform duration-500 sm:group-hover:scale-110"
            loading="lazy"
            draggable="false" />
        )}
        {/* Watermark overlay */}
        <div className="absolute inset-0 pointer-events-none opacity-20 flex items-center justify-center">
          <div className="text-white text-xs font-bold transform rotate-45 whitespace-nowrap select-none">
            © Dr. Abel U. Osagie
          </div>
        </div>
      </div>
      {/* Phones have no hover, so the title strip stays visible there. */}
      <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/85 via-black/40 to-transparent sm:inset-0 sm:from-black/80 sm:via-black/20 opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity duration-300 flex flex-col justify-end p-2.5 sm:p-4">
        <p className="text-white font-semibold text-xs sm:text-sm line-clamp-2">{img.title}</p>
        <div className="flex gap-2 mt-1">
          <span className="text-xs px-2 py-0.5 rounded-full bg-gold/80 text-navy">{img.category}</span>
          <span className="text-xs px-2 py-0.5 rounded-full bg-white/20 text-white">{img.subcategory}</span>
        </div>
      </div>
    </div>);

}

export default function Gallery() {
  const [activeCategory, setActiveCategory] = useState("All");
  const [activeSubcategory, setActiveSubcategory] = useState("All");
  const [query, setQuery] = useState("");
  const [lightboxIdx, setLightboxIdx] = useState(null);
  const [images, setImages] = useState(galleryImages.map(normalizeGalleryImage));
  const [loaded, setLoaded] = useState(false);
  const { data: content } = useSiteContent('gallery');

  useEffect(() => {
    let active = true;
    fetchCmsGallery().then(items => {
      if (active) setImages(items);
      setLoaded(true);
    });
    return () => { active = false; };
  }, []);

  const categories = useMemo(() => distinctLabels(images, 'category'), [images]);
  const subcategories = useMemo(() => distinctLabels(images, 'subcategory'), [images]);

  useEffect(() => {
    if (activeCategory !== "All" &&
        !categories.some(cat => normalizeText(cat) === normalizeText(activeCategory))) {
      setActiveCategory("All");
    }
  }, [categories, activeCategory]);

  useEffect(() => {
    if (activeSubcategory !== "All" &&
        !subcategories.some(sub => normalizeText(sub) === normalizeText(activeSubcategory))) {
      setActiveSubcategory("All");
    }
  }, [subcategories, activeSubcategory]);

  const filtered = useMemo(() => {
    const cat = activeCategory === "All" ? '' : normalizeText(activeCategory);
    const sub = activeSubcategory === "All" ? '' : normalizeText(activeSubcategory);
    const q = normalizeText(query);
    return images.filter(img => {
      if (cat && normalizeText(img.category) !== cat) return false;
      if (sub && normalizeText(img.subcategory) !== sub) return false;
      if (q && ![img.title, img.category, img.subcategory].some(v => normalizeText(v).includes(q))) return false;
      return true;
    });
  }, [activeCategory, activeSubcategory, query, images]);

  const openLightbox = (idx) => setLightboxIdx(idx);
  const closeLightbox = () => setLightboxIdx(null);
  const prevImage = () => setLightboxIdx((i) => i > 0 ? i - 1 : filtered.length - 1);
  const nextImage = () => setLightboxIdx((i) => i < filtered.length - 1 ? i + 1 : 0);

  useEffect(() => {
    if (lightboxIdx === null) return;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setLightboxIdx(null);
      else if (e.key === 'ArrowLeft') setLightboxIdx((i) => (i > 0 ? i - 1 : filtered.length - 1));
      else if (e.key === 'ArrowRight') setLightboxIdx((i) => (i < filtered.length - 1 ? i + 1 : 0));
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [lightboxIdx, filtered.length]);

  const currentImage = lightboxIdx !== null ? filtered[lightboxIdx] : null;

  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-7xl mx-auto section-px">
        <Sections page="gallery">
        <Section id="header">
        <SectionHeading title={content.heading || DEFAULT_GALLERY_PAGE.heading} subtitle={content.subtitle || DEFAULT_GALLERY_PAGE.subtitle} />
        </Section>

        <Section id="intro">
        <div className="bg-card border border-border rounded-xl p-4 sm:p-6 mb-8">
          <p className="text-sm text-muted-foreground mb-4">Welcome to my GIS and Cartography Gallery — a curated collection of maps produced using ArcGIS, QGIS, Generic Mapping Tools (GMT), and other spatial analysis platforms. These maps represent research outputs, teaching resources, and professional GIS consultancy work spanning multiple countries and disciplines.

          </p>
<div className="flex flex-col gap-3">
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search by title, category, or subcategory..."
              aria-label="Search gallery"
              className="h-10 rounded-md border border-input bg-background px-3 text-sm"
            />
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mr-1">Category</span>
              {categories.map((cat) =>
                <button
                  key={cat}
                  onClick={() => setActiveCategory(cat)}
                  className={`px-3 py-1.5 rounded-full text-sm font-medium transition-all whitespace-nowrap ${
                    activeCategory === cat ?
                    'bg-gold text-navy' :
                    'bg-muted text-muted-foreground hover:text-foreground hover:bg-muted/80'}`
                  }>
                  {cat}
                </button>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mr-1">Subcategory</span>
              {subcategories.map((sub) =>
                <button
                  key={sub}
                  onClick={() => setActiveSubcategory(sub)}
                  className={`px-3 py-1.5 rounded-full text-sm font-medium transition-all whitespace-nowrap ${
                    activeSubcategory === sub ?
                    'bg-gold text-navy' :
                    'bg-muted text-muted-foreground hover:text-foreground hover:bg-muted/80'}`
                  }>
                  {sub}
                </button>
              )}
            </div>
          </div>
        </div>
        </Section>

        <Section id="grid">
        <div className="columns-2 sm:columns-3 lg:columns-4 gap-3 sm:gap-4">
          {filtered.map((img, idx) =>
          <GalleryCard key={img.id} img={img} onClick={() => openLightbox(idx)} />
          )}
        </div>

        {filtered.length === 0 &&
        <p className="text-center text-muted-foreground py-16">No images found for this category.</p>
        }
        </Section>
        </Sections>
      </div>

      {/* Lightbox */}
      {currentImage &&
      <div className="fixed inset-0 z-50 bg-black/95 flex items-center justify-center" onClick={closeLightbox}>
          <div className="absolute top-4 right-4 flex items-center gap-2 z-10">
            <a
              href={currentImage.url || currentImage.src}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              className="p-2 rounded-lg bg-white/10 text-white hover:bg-white/20 transition-colors"
              aria-label="Open full size">
            
              <Maximize2 className="w-5 h-5" />
            </a>
            <button onClick={closeLightbox} className="p-2 rounded-lg bg-white/10 text-white hover:bg-white/20 transition-colors" aria-label="Close lightbox">
              <X className="w-5 h-5" />
            </button>
          </div>
          <button
          onClick={(e) => {e.stopPropagation();prevImage();}}
          className="absolute left-2 sm:left-4 z-10 p-2.5 sm:p-2 rounded-full bg-black/50 sm:bg-white/10 text-white hover:bg-white/20 transition-colors"
          aria-label="Previous image">
          
            <ChevronLeft className="w-6 h-6" />
          </button>
          <div className="max-w-4xl max-h-[85vh] px-4" onClick={(e) => e.stopPropagation()}>
            <div className="relative">
              <img
              src={currentImage.src}
              alt={currentImage.title}
              referrerPolicy="no-referrer"
              className="max-w-full max-h-[75vh] object-contain mx-auto rounded-lg"
              draggable="false" />
              {/* Lightbox watermark */}
              <div className="absolute inset-0 pointer-events-none flex items-center justify-center">
                <div className="text-white text-lg font-bold transform rotate-45 whitespace-nowrap select-none opacity-30">
                  © Dr. Abel U. Osagie
                </div>
              </div>
            </div>
          
            <div className="text-center mt-4">
              <h3 className="text-white font-heading text-lg font-semibold">{currentImage.title}</h3>
              <div className="flex items-center justify-center gap-2 mt-2">
                <span className="text-xs px-2.5 py-0.5 rounded-full bg-gold/80 text-navy">{currentImage.category}</span>
                <span className="text-xs px-2.5 py-0.5 rounded-full bg-white/20 text-white">{currentImage.subcategory}</span>
              </div>
            </div>
          </div>
          <button
          onClick={(e) => {e.stopPropagation();nextImage();}}
          className="absolute right-2 sm:right-4 z-10 p-2.5 sm:p-2 rounded-full bg-black/50 sm:bg-white/10 text-white hover:bg-white/20 transition-colors"
          aria-label="Next image">
          
            <ChevronRight className="w-6 h-6" />
          </button>
        </div>
      }
    </div>);

}