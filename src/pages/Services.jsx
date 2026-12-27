import React, { useState, useRef, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { services as defaultServices } from '@/lib/publications-data';
import { useCmsItems, normalizeServiceCard, fetchCmsTraining, useSiteContent } from '@/lib/cms-client';
import SectionHeading from '@/components/shared/SectionHeading';
import { DEFAULT_SERVICES_TEXT, DEFAULT_TRAINING_SECTION } from '@/lib/site-content-defaults';
import { Map, Activity, BarChart3, Briefcase, GraduationCap, Users, FolderKanban, Globe, ChevronDown, ChevronUp, Send, ArrowRight, X, Loader2, Sparkles, Clock } from 'lucide-react';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import { useServiceRequest } from '@/context/ServiceRequestContext';
import Sections, { Section } from '@/components/layout/Sections';

const GAS_URL_QTI = "https://script.google.com/macros/s/AKfycbwkos6iraGXj2xJ2wNH9YVcvhMpEtVO9h9L4wBLpg89qBuw0yXzlkGVdoN2QAriJVCk/exec?embed=true";

const iconMap = { Map, Activity, BarChart3, Briefcase, GraduationCap, Users, FolderKanban, Globe };

const assetUrl = (path) => `${import.meta.env.BASE_URL || "/"}${path.replace(/^\//, "")}`;

/*
 * Image files go in public/services/ (4:3, e.g. 1600x1200).
 * Until a file exists, that service shows its icon fallback.
 *
 * Append this shared style to every prompt:
 *   "Realistic editorial photograph, university and research consulting setting,
 *    soft natural daylight, clean modern composition, muted navy tones with warm
 *    gold accents, 35mm lens, 4:3, centred subject, no text, logos or watermarks."
 *
 * gis-mapping.jpg: a geospatial analyst studying layered satellite imagery and
 *   terrain maps on two large monitors.
 * geophysical-surveys.jpg: a field team in safety vests laying out electrodes and
 *   cables beside a resistivity meter on open ground.
 * data-analytics.jpg: a researcher reviewing charts and dashboards on a wide
 *   monitor, screen content abstract and unreadable.
 * consultancy.jpg: an adviser and two clients discussing documents at a table in a
 *   bright office.
 * training-capacity-building.jpg: a facilitator leading a hands-on computer
 *   workshop with adult trainees.
 * conference-management.jpg: a speaker on stage in a full conference hall, seen
 *   from behind the audience.
 * project-management.jpg: a small team planning around a wall board with a Gantt
 *   timeline and sticky notes.
 * web-design.jpg: a designer's desk with a website layout on a laptop, code on a
 *   second screen and paper wireframes.
 * free-qti.jpg: a teacher at a laptop building a multiple-choice quiz, printed
 *   question papers alongside, screen showing a simple quiz layout.
 */
const SERVICE_IMAGES = {
  'gis-mapping': 'gis-mapping.jpg',
  'geophysical-surveys': 'geophysical-surveys.jpg',
  'data-analytics': 'data-analytics.jpg',
  'consultancy': 'consultancy.jpg',
  'training-capacity-building': 'training-capacity-building.jpg',
  'conference-management': 'conference-management.jpg',
  'project-management': 'project-management.jpg',
  'web-design': 'web-design.jpg',
};

const SERVICE_LABELS = {
  'gis-mapping': 'For researchers, planners and organisations',
  'geophysical-surveys': 'For hydrogeologists, engineers and exploration teams',
  'data-analytics': 'For academics and industry teams',
  'consultancy': 'For institutions, projects and researchers',
  'training-capacity-building': 'For individuals, departments and organisations',
  'conference-management': 'For conference organisers and associations',
  'project-management': 'For research and ICT projects',
  'web-design': 'For institutions, businesses and educators',
};

const FREE_QTI_POINTS = [
  'Supports multiple question types',
  'LMS-compatible export',
  'Batch processing',
  'Automatic formatting',
  'Error validation',
];

function slugify(text) {
  return String(text || '')
    .toLowerCase()
    .replace(/&/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

function ServiceRow({ item, index }) {
  const { ref, isVisible } = useScrollReveal();
  const [expanded, setExpanded] = useState(false);
  const Icon = iconMap[item.icon] || Globe;
  const reverse = index % 2 === 1;
  const imageSrc = item.image ? assetUrl(`/services/${item.image}`) : null;
  const [failedSrc, setFailedSrc] = useState(null);

  return (
    <article
      ref={ref}
      className={`grid md:grid-cols-2 gap-8 md:gap-14 items-center py-10 sm:py-14 border-t border-border transition-all duration-700 ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      }`}
    >
      <div className={reverse ? 'md:order-2' : ''}>
        <div className="flex items-center gap-3 mb-4">
          <span className="font-heading text-sm font-bold tracking-widest text-gold">({item.number})</span>
          {item.free && (
            <span className="inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-wide bg-gold/15 text-gold rounded-full px-2.5 py-1">
              <Sparkles className="w-3 h-3" /> Free
            </span>
          )}
        </div>
        <p className="text-xs sm:text-sm text-muted-foreground mb-2">{item.label}</p>
        <h3 className="text-display-sm font-bold mb-3">{item.title}</h3>
        <p className="text-sm sm:text-base text-muted-foreground leading-relaxed">{item.description}</p>

        {item.points?.length > 0 && (
          <>
            <button
              type="button"
              onClick={() => setExpanded(!expanded)}
              aria-expanded={expanded}
              className="mt-5 inline-flex items-center gap-1 text-sm font-medium text-gold hover:underline"
            >
              {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              {expanded ? 'Show less' : 'See what is included'}
            </button>
            {expanded && (
              <ul className="mt-4 grid sm:grid-cols-2 gap-x-6 gap-y-2">
                {item.points.map((point, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-muted-foreground">
                    <span className="w-1.5 h-1.5 rounded-full bg-gold shrink-0 mt-1.5" />
                    {point}
                  </li>
                ))}
              </ul>
            )}
          </>
        )}

        <div className="mt-5">
          <button
            type="button"
            onClick={item.onAction}
            className="inline-flex items-center gap-2 text-sm font-semibold text-gold hover:underline"
          >
            {item.actionLabel} <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className={reverse ? 'md:order-1' : ''}>
        {imageSrc && imageSrc !== failedSrc ? (
          <div className="rounded-2xl overflow-hidden border border-border bg-muted aspect-[4/3] shadow-sm">
            <img
              src={imageSrc}
              alt={item.title}
              width="1600"
              height="1200"
              loading="lazy"
              decoding="async"
              onError={() => setFailedSrc(imageSrc)}
              className="w-full h-full object-cover"
            />
          </div>
        ) : (
          <div className="rounded-2xl border border-border bg-card aspect-[4/3] flex items-center justify-center">
            <div className="w-20 h-20 rounded-2xl bg-gold/10 flex items-center justify-center">
              <Icon className="w-10 h-10 text-gold" />
            </div>
          </div>
        )}
      </div>
    </article>
  );
}

function TrainingCard({ programme }) {
  const { ref, isVisible } = useScrollReveal();
  return (
    <div
      ref={ref}
      className={`bg-card border border-border rounded-xl p-6 hover:border-gold/40 hover:shadow-md transition-all duration-500 flex flex-col ${isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}
    >
      <h3 className="text-display-sm font-semibold mb-2">{programme?.title || 'Untitled'}</h3>
      <p className="text-sm text-muted-foreground mb-4 flex-1">{programme?.description || ''}</p>
      <div className="flex items-center gap-2 text-sm text-muted-foreground mb-5">
        <Clock className="w-4 h-4 text-gold" />
        <span>{programme?.duration || ''}</span>
      </div>
    </div>
  );
}

export default function Services() {  const [qtiModalOpen, setQtiModalOpen] = useState(false);
  const [qtiLoading, setQtiLoading] = useState(true);
  const iframeRef = useRef(null);
  const { open: openServiceModal } = useServiceRequest();
  const { data: content } = useSiteContent('services');
  const { data: trainingContent } = useSiteContent('services', 'training');
  const services = useCmsItems('Services', normalizeServiceCard, defaultServices);
  const [trainingProgrammes, setTrainingProgrammes] = useState([]);
  const [trainingLoaded, setTrainingLoaded] = useState(false);

  const heading = content.servicesHeading || DEFAULT_SERVICES_TEXT.servicesHeading;
  const subtitle = content.servicesSubtitle || DEFAULT_SERVICES_TEXT.servicesSubtitle;
  const qtiTitle = content.qtiTitle || DEFAULT_SERVICES_TEXT.qtiTitle;
  const qtiDescription = content.qtiDescription || DEFAULT_SERVICES_TEXT.qtiDescription;
  const { data: freeContent } = useSiteContent('services', 'free-qti');
  const freePoints = freeContent.points
    ? String(freeContent.points).split('\n').map(line => line.trim()).filter(Boolean)
    : FREE_QTI_POINTS;
  const ctaHeading = content.ctaHeading || DEFAULT_SERVICES_TEXT.ctaHeading;
  const ctaSubtitle = content.ctaSubtitle || DEFAULT_SERVICES_TEXT.ctaSubtitle;

  useEffect(() => {
    if (!qtiModalOpen) return;
    const onKey = (e) => { if (e.key === "Escape") closeQtiModal(); };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [qtiModalOpen]);

  useEffect(() => () => { document.body.style.overflow = ""; }, []);

  useEffect(() => {
    let active = true;
    fetchCmsTraining()
      .then(items => {
        if (active) setTrainingProgrammes(Array.isArray(items) ? items : []);
        setTrainingLoaded(true);
      })
      .catch(() => {
        if (active) setTrainingProgrammes([]);
        setTrainingLoaded(true);
      });
    return () => { active = false; };
  }, []);

  function openQtiModal() {
    setQtiLoading(true);
    setQtiModalOpen(true);
    document.body.style.overflow = "hidden";
  }

  function closeQtiModal() {
    setQtiModalOpen(false);
    document.body.style.overflow = "";
    if (iframeRef.current) {
      iframeRef.current.src = "about:blank";
    }
  }

  const items = [
    {
      key: 'free-qti',
      number: '01',
      free: true,
      label: 'Free tool — for teachers, trainers and exam setters',
      title: qtiTitle,
      description: qtiDescription,
      points: freePoints,
      image: 'free-qti.jpg',
      icon: 'Globe',
      actionLabel: 'Open the free tool',
      onAction: openQtiModal,
    },
    ...services.map((s, i) => {
      const slug = slugify(s.title);
      return {
        key: s.id,
        number: String(i + 2).padStart(2, '0'),
        label: SERVICE_LABELS[slug] || 'Professional service',
        title: s.title,
        description: s.description,
        points: s.subservices,
        image: SERVICE_IMAGES[slug],
        icon: s.icon,
        actionLabel: 'Request this service',
        onAction: () => openServiceModal('Service'),
      };
    }),
  ];

  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-6xl mx-auto section-px">
        <Sections page="services">
        <Section id="header">
        <header className="max-w-3xl mb-12 sm:mb-16">
          <p className="text-xs font-semibold tracking-[0.2em] uppercase text-gold mb-3">What I do</p>
          <h1 className="text-display-md font-bold mb-3">{heading}</h1>
          <p className="text-sm sm:text-base text-muted-foreground leading-relaxed">{subtitle}</p>
          <div className="mt-5 h-1 w-20 bg-gold rounded-full" />
        </header>
        </Section>

        <Section id="cards">
        <div>
          {items.map((item, i) => (
            <ServiceRow key={item.key} item={item} index={i} />
          ))}
        </div>
        </Section>

        {/* Training Programmes */}
        <Section id="training">
        <section className="mt-16 sm:mt-20">
          <SectionHeading title={trainingContent.heading || DEFAULT_TRAINING_SECTION.heading} subtitle={trainingContent.subtitle || DEFAULT_TRAINING_SECTION.subtitle} />
          <div className="grid md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {trainingProgrammes.filter(Boolean).map(p => (
              <TrainingCard key={p?.title || p?.id} programme={p} />
            ))}
          </div>
          <div className="mt-10 text-center">
            <button
              onClick={() => openServiceModal('Interest')}
              className="inline-flex items-center gap-2 px-8 py-3 bg-gold text-white dark:text-navy font-bold rounded-lg hover:bg-gold/90 transition-all hover:shadow-lg hover:shadow-gold/20"
            >
              <Send className="w-4 h-4" /> Register Interest
            </button>
          </div>
        </section>
        </Section>

        {/* Closing call to action */}
        <Section id="cta">
        <section className="mt-12 sm:mt-16 rounded-2xl bg-navy text-white p-8 sm:p-12 relative overflow-hidden">
          <div className="absolute -top-16 -right-16 w-56 h-56 rounded-full bg-gold/15 blur-3xl" aria-hidden="true" />
          <div className="relative max-w-2xl">
            <h2 className="text-display-sm font-bold text-gold mb-3">{ctaHeading}</h2>
            <p className="text-sm sm:text-base text-white/80 mb-7 leading-relaxed">{ctaSubtitle}</p>
            <div className="flex flex-col sm:flex-row gap-3">
              <button
                onClick={() => openServiceModal('Service')}
                className="inline-flex items-center justify-center gap-2 px-7 py-3 bg-gold text-white dark:text-navy font-bold rounded-lg hover:bg-gold/90 transition-all hover:shadow-lg hover:shadow-gold/20"
              >
                <Send className="w-4 h-4" /> Request a Service
              </button>
              <Link
                to="/contact"
                className="inline-flex items-center justify-center gap-2 px-7 py-3 border border-white/30 text-white font-semibold rounded-lg hover:bg-white/10 transition-colors"
              >
                Other ways to reach me <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>
        </section>
        </Section>
        </Sections>
      </div>

      {/* QTI Modal */}
      {qtiModalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-2 sm:p-4">
          <div className="absolute inset-0 bg-black/60" onClick={closeQtiModal} />
          <div className="relative bg-card w-full max-w-5xl rounded-2xl shadow-2xl flex flex-col overflow-hidden h-[90dvh] sm:h-[85vh]">
            <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-navy">
              <h3 className="font-heading font-bold text-base md:text-lg text-gold truncate pr-2">
                {qtiTitle}
              </h3>
              <button onClick={closeQtiModal} className="p-2 rounded-lg hover:bg-white/10 transition-colors shrink-0" aria-label="Close">
                <X className="w-5 h-5 text-white" />
              </button>
            </div>
            <div className="relative flex-1 w-full">
              {qtiLoading && (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-card text-muted-foreground text-sm">
                  <Loader2 className="w-6 h-6 text-gold animate-spin" />
                  <span>Loading tool…</span>
                </div>
              )}
              <iframe
                ref={iframeRef}
                src={GAS_URL_QTI}
                onLoad={() => setQtiLoading(false)}
                className="w-full h-full border-0"
                title="Convert Texts to QTI Form"
              />
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
