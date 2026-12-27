import React, { useEffect, useState } from 'react';
import { ExternalLink, FlaskConical, Play, X, Loader2 } from 'lucide-react';
import SectionHeading from '@/components/shared/SectionHeading';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import { useSiteContent, useCmsItems, normalizeSoftwareTool } from '@/lib/cms-client';
import { DEFAULT_SOFTWARE_PAGE } from '@/lib/site-content-defaults';
import Sections, { Section } from '@/components/layout/Sections';

const NO_CMS_TOOLS = [];

// A Streamlit app URL can be shown inside the card.
function embedUrlFor(tool) {
  if (tool.videoUrl) return tool.videoUrl;
  if (tool.url && tool.url.includes('streamlit.app')) {
    return tool.url.includes('?') ? `${tool.url}&embed=true` : `${tool.url}?embed=true`;
  }
  return '';
}

// Cards come from the Software tab, in sheet order. A sheet row with the same
// name or URL as one of the code cards below keeps that card's extras, such as
// its tagline and embed height. The code list is the fallback for when the tab
// cannot be read or is empty.
const slug = (text) => String(text || '').trim().toLowerCase().replace(/\s+/g, '-');
const urlKey = (url) => String(url || '').trim().toLowerCase().replace(/\/+$/, '');

function withExtras(row, codeTools) {
  const base = codeTools.find(
    (tool) => slug(tool.name) === slug(row.name) || (tool.url && urlKey(tool.url) === urlKey(row.url)),
  );
  const embedUrl = embedUrlFor(row) || (base ? base.embedUrl : '');
  return {
    id: (base && base.id) || row.id,
    name: row.name || (base ? base.name : ''),
    tagline: base ? base.tagline : '',
    description: row.description || (base ? base.description : ''),
    features: row.features.length > 0 ? row.features : (base ? base.features : []),
    url: row.url || (base ? base.url : ''),
    embedUrl,
    wide: Boolean(embedUrl) || Boolean(base && base.wide),
    note: base ? base.note : '',
    embedScale: base ? base.embedScale : undefined,
    embedHeight: base ? base.embedHeight : undefined,
    embedMinHeight: base ? base.embedMinHeight : undefined,
    autoOpen: base ? base.autoOpen : false,
    hideMeta: true,
    hideIcon: true,
    hideActions: false,
  };
}

const softwareTools = [
  {
    id: 'cpd-animation',
    name: 'CPD-EST Demo',
    tagline: 'An interactive CWT and WFT Curie-point depth estimation from a moving window across magnetic anomaly grid over Nigeria',
    description: '',
    features: [],
    url: 'https://osagie-czxudmfgnndqsgtwjacvry.streamlit.app/',
    embedUrl: 'https://osagie-czxudmfgnndqsgtwjacvry.streamlit.app/?embed=true',
    wide: true,
    note: '',
    embedScale: 0.8,
    embedHeight: '568px',
    embedMinHeight: '480px',
    autoOpen: true,
    hideMeta: true,
    hideIcon: true,
    hideActions: false,
  },
  {
    id: 'cpd-estimator',
    name: 'CPD-EST',
    tagline: 'Curie-point depth estimation from magnetic data.',
    description:
      'A web front end for Curie-point depth analysis. Upload magnetic grid data, define an analysis area, and run WFT/CWT workflows with downloadable results.',
    features: [
      'Magnetic data upload (.xyz, .csv, .dat, .txt, .grd)',
      'Lon/lat range or shapefile analysis extent',
      'WFT and CWT workflows with Auto-�',
      'ZIP download of CSV and map outputs',
    ],
    url: 'https://osagie-3t88jkkpasrnafmaqf6hr9.streamlit.app/',
    embedUrl: 'https://osagie-3t88jkkpasrnafmaqf6hr9.streamlit.app/?embed=true',
    wide: true,
    note: '',
    embedHeight: 'clamp(420px, 72vh, 860px)',
    embedMinHeight: '420px',
    autoOpen: true,
    hideMeta: true,
    hideIcon: true,
  },
  {
    id: 'qti-converter',
    name: 'Convert Texts to QTI',
    status: '',
    tagline: 'Converts plain text questions into QTI format for Learning Management Systems.',
    description: 'Converts plain text questions into QTI (Question & Test Interoperability) format for Learning Management Systems.',
    features: [
      'Supports multiple question types',
      'LMS-compatible export',
      'Batch processing',
      'Automatic formatting',
      'Error validation',
    ],
    url: 'https://script.google.com/macros/s/AKfycbwkos6iraGXj2xJ2wNH9YVcvhMpEtVO9h9L4wBLpg89qBuw0yXzlkGVdoN2QAriJVCk/exec',
    embedUrl: 'https://script.google.com/macros/s/AKfycbwkos6iraGXj2xJ2wNH9YVcvhMpEtVO9h9L4wBLpg89qBuw0yXzlkGVdoN2QAriJVCk/exec',
    wide: true,
    note: '',
    autoOpen: false,
    hideMeta: true,
    hideIcon: true,
    hideActions: false,
  },
];

function SoftwareCard({ tool, index }) {
  const { ref, isVisible } = useScrollReveal(0.1, index * 150);
  const [showEmbed, setShowEmbed] = useState(Boolean(tool.autoOpen));
  const [embedLoading, setEmbedLoading] = useState(true);
  const reveal = (delay = 0) => ({
    className: `transition-all duration-700 ${isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-4'}`,
    style: { transitionDelay: `${delay}ms` },
  });

  useEffect(() => {
    if (!showEmbed) return undefined;
    const timer = setTimeout(() => setEmbedLoading(false), 8000);
    return () => clearTimeout(timer);
  }, [showEmbed]);

  return (
    <article
      ref={ref}
      id={tool.id}
      className={`bg-card border border-border rounded-xl p-6 sm:p-7 flex flex-col transition-all duration-700 hover:border-gold/40 hover:shadow-md ${
        tool.wide ? 'md:col-span-2 xl:col-span-3' : ''
      } ${isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}
    >
      {!tool.hideMeta && (
        <div className={`flex flex-wrap items-center gap-3 mb-4 ${reveal(100).className}`} style={reveal(100).style}>
          <span className="font-heading text-sm font-bold tracking-widest text-gold">
            ({String(index + 1).padStart(2, '0')})
          </span>
          {tool.status && (
            <span className="inline-flex items-center text-xs font-semibold uppercase tracking-wide bg-gold/15 text-gold rounded-full px-2.5 py-1">
              {tool.status}
            </span>
          )}
        </div>
      )}

      {!tool.hideIcon && (
        <div className={`w-12 h-12 rounded-xl bg-gold/10 border border-gold/20 flex items-center justify-center mb-5 ${reveal(120).className}`} style={reveal(120).style}>
          <FlaskConical className="w-6 h-6 text-gold" />
        </div>
      )}

      <h2 className={`text-display-sm font-bold mb-2 ${reveal(160).className}`} style={reveal(160).style}>{tool.name}</h2>
      {tool.tagline && <p className={`text-sm sm:text-base text-foreground/90 mb-3 ${reveal(220).className}`} style={reveal(220).style}>{tool.tagline}</p>}
      {tool.id === 'cpd-animation' ? (
        <p className={`text-sm text-foreground/80 font-medium flex flex-wrap items-center gap-2 ${reveal(280).className}`} style={reveal(280).style}>
          <span>Click the</span>
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded border border-[#475569] bg-[#1e293b] text-[#f1f5f9] text-xs font-semibold leading-none shadow-sm" aria-hidden="true">
            <span className="text-[10px] leading-none">▶</span>
            <span>Play</span>
          </span>
          <span>button in the demo below to start.</span>
        </p>
      ) : tool.description && <p className={`${tool.descriptionClassName || 'text-sm text-muted-foreground leading-relaxed'} ${reveal(280).className}`} style={reveal(280).style}>{tool.description}</p>}

      {tool.features?.length > 0 && (
        <ul className="mt-5 space-y-2">
          {tool.features.map((feature, i) => (
            <li key={feature} className={`flex items-start gap-2 text-sm text-muted-foreground ${reveal(320 + i * 60).className}`} style={reveal(320 + i * 60).style}>
              <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-gold shrink-0" />
              <span>{feature}</span>
            </li>
          ))}
        </ul>
      )}

      {showEmbed && tool.embedUrl && (
        <div className={`mt-5 rounded-xl border border-border overflow-hidden bg-background transition-all duration-700 ${isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-4'}`} style={{ transitionDelay: '360ms' }}>
          <div
            className="relative w-full overflow-hidden"
            style={{ height: tool.embedHeight || '85vh', minHeight: tool.embedMinHeight || '700px' }}
          >
            {embedLoading && (
              <div className="absolute inset-0 z-10 flex flex-col items-center justify-center gap-2 bg-card/95 text-muted-foreground text-sm pointer-events-none">
                <Loader2 className="w-6 h-6 text-gold animate-spin" />
                <span>Loading app.</span>
              </div>
            )}
            <iframe
              src={tool.embedUrl}
              title={tool.name}
              className="border-0 absolute top-0 left-0 origin-top-left"
              style={tool.embedScale ? {
                width: `${100 / tool.embedScale}%`,
                height: `${100 / tool.embedScale}%`,
                transform: `scale(${tool.embedScale})`,
              } : { width: '100%', height: '100%' }}
              loading="lazy"
              onLoad={() => setEmbedLoading(false)}
              onError={() => setEmbedLoading(false)}
            />
          </div>
        </div>
      )}

      {!tool.hideActions && (
        <div className="mt-6 pt-5 border-t border-border flex flex-wrap items-center gap-3">
          {tool.embedUrl ? (
            <button
              type="button"
              onClick={() => { setShowEmbed((v) => !v); setEmbedLoading(true); }}
              className="inline-flex items-center gap-2 px-4 py-2.5 bg-gold text-white dark:text-navy font-semibold rounded-md hover:bg-gold/90 transition-colors text-sm"
            >
              {showEmbed ? <X className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              {showEmbed ? 'Close app' : 'Load app'}
            </button>
          ) : (
            <span className="inline-flex items-center gap-2 px-4 py-2.5 border border-border text-muted-foreground rounded-md text-sm">
              Embed link coming soon
            </span>
          )}
          {tool.url && (
            <a
              href={tool.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 text-sm font-medium text-gold hover:underline"
            >
              Open in new tab <ExternalLink className="w-4 h-4" />
            </a>
          )}
          {tool.note && <p className="w-full text-xs text-muted-foreground">{tool.note}</p>}
        </div>
      )}

    </article>
  );
}

export default function Software() {
  const { data: content } = useSiteContent('software');
  const cmsTools = useCmsItems('Software', normalizeSoftwareTool, NO_CMS_TOOLS);
  const tools = cmsTools.length > 0 ? cmsTools.map((row) => withExtras(row, softwareTools)) : softwareTools;
  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-7xl mx-auto section-px">
        <Sections page="software">
          <Section id="header">
            <SectionHeading
              title={content.heading || DEFAULT_SOFTWARE_PAGE.heading}
              subtitle={content.subtitle || DEFAULT_SOFTWARE_PAGE.subtitle}
            />
          </Section>

          <Section id="tools">
            <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-6">
              {tools.map((tool, index) => (
                <SoftwareCard key={tool.id} tool={tool} index={index} />
              ))}
            </div>
          </Section>
        </Sections>
      </div>
    </div>
  );
}
