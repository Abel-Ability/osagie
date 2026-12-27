import React, { useEffect, useState } from 'react';
import { ExternalLink, FlaskConical, ArrowUpRight, Play, X, Loader2 } from 'lucide-react';
import SectionHeading from '@/components/shared/SectionHeading';
import { useScrollReveal } from '@/hooks/useScrollReveal';

const softwareTools = [
  {
    id: 'cpd-animation',
    name: 'How CPD-EST works',
    status: 'How it works',
    tagline: 'Animated walkthrough of Curie-point depth estimation.',
    description: '',
    features: [
      'Windowed Fourier Transform (WFT) worked example',
      'Continuous Wavelet Transform (CWT) worked example',
      'Mean removal, 2D spectrum, radial average, and line fits',
      'Sweep across all window positions to map Curie-point depth',
    ],
    url: 'https://osagie-czxudmfgnndqsgtwjacvry.streamlit.app/',
    embedUrl: 'https://osagie-czxudmfgnndqsgtwjacvry.streamlit.app/?embed=true',
    wide: true,
    note: '',
    embedScale: 0.8,
    embedHeight: '568px',
    embedMinHeight: '480px',
  },
  {
    id: 'cpd-estimator',
    name: 'CPD Estimator',
    status: 'In development',
    tagline: 'Curie-point depth estimation from magnetic data.',
    description:
      'A web front end for Curie-point depth analysis. Upload magnetic grid data, define an analysis area, and run WFT/CWT workflows with downloadable results.',
    features: [
      'Magnetic data upload (.xyz, .csv, .dat, .txt, .grd)',
      'Lon/lat range or shapefile analysis extent',
      'WFT and CWT workflows with Auto-β',
      'ZIP download of CSV and map outputs',
    ],
    url: 'https://osagie-3t88jkkpasrnafmaqf6hr9.streamlit.app/',
    embedUrl: 'https://osagie-3t88jkkpasrnafmaqf6hr9.streamlit.app/?embed=true',
    wide: true,
    note: '',
  },
];

function SoftwareCard({ tool, index }) {
  const { ref, isVisible } = useScrollReveal();
  const [showEmbed, setShowEmbed] = useState(false);
  const [embedLoading, setEmbedLoading] = useState(true);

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
      <div className="flex flex-wrap items-center gap-3 mb-4">
        <span className="font-heading text-sm font-bold tracking-widest text-gold">
          ({String(index + 1).padStart(2, '0')})
        </span>
        {tool.status && (
          <span className="inline-flex items-center text-xs font-semibold uppercase tracking-wide bg-gold/15 text-gold rounded-full px-2.5 py-1">
            {tool.status}
          </span>
        )}
      </div>

      <div className="w-12 h-12 rounded-xl bg-gold/10 border border-gold/20 flex items-center justify-center mb-5">
        <FlaskConical className="w-6 h-6 text-gold" />
      </div>

      <h2 className="text-display-sm font-bold mb-2">{tool.name}</h2>
      {tool.tagline && <p className="text-sm sm:text-base text-foreground/90 mb-3">{tool.tagline}</p>}
      {tool.description && <p className="text-sm text-muted-foreground leading-relaxed">{tool.description}</p>}

      {tool.features?.length > 0 && (
        <ul className="mt-5 space-y-2">
          {tool.features.map((feature) => (
            <li key={feature} className="flex items-start gap-2 text-sm text-muted-foreground">
              <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-gold shrink-0" />
              <span>{feature}</span>
            </li>
          ))}
        </ul>
      )}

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

      {showEmbed && tool.embedUrl && (
        <div className="mt-5 rounded-xl border border-border overflow-hidden bg-background">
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
    </article>
  );
}

export default function Software() {
  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-7xl mx-auto section-px">
        <SectionHeading
          title="Software"
          subtitle="Research and academic software tools, with web interfaces where available."
        />

        <div className="bg-card border border-border rounded-xl p-4 sm:p-6 mb-10">
          <div className="flex items-start gap-3">
            <ArrowUpRight className="w-5 h-5 text-gold shrink-0 mt-0.5" />
            <p className="text-sm text-muted-foreground">
              This page will grow as more tools are released. Each tool has its own card with details and an access link when available.
            </p>
          </div>
        </div>

        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-6">
          {softwareTools.map((tool, index) => (
            <SoftwareCard key={tool.id} tool={tool} index={index} />
          ))}
        </div>
      </div>
    </div>
  );
}
