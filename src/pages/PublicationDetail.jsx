import React, { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { publications } from '@/lib/publications-data';
import { fetchCmsPublications } from '@/lib/cms-client';
import { buildPublicationSlugMap, formatApaCitation, formatBibtexCitation } from '@/lib/publication-utils';
import { renderAuthors } from '@/components/publications/AuthorsText';
import { ArrowLeft, Copy, Download, ExternalLink, BookOpen } from 'lucide-react';
import { useToast } from '@/components/ui/use-toast';

export default function PublicationDetail() {
  const { slug } = useParams();
  const { toast } = useToast();
  const [pubs, setPubs] = useState(publications);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    fetchCmsPublications()
      .then(items => {
        if (!active) return;
        if (items.length) setPubs(items);
        setLoaded(true);
      })
      .catch(() => { if (active) setLoaded(true); });
    return () => { active = false; };
  }, []);

  const entry = useMemo(() => {
    const map = buildPublicationSlugMap([...pubs].sort((a, b) => b.year - a.year));
    return map.find(item => item.slug === slug) || null;
  }, [pubs, slug]);

  const copyCitation = async (text, label) => {
    try {
      await navigator.clipboard.writeText(text);
      toast({ title: `${label} citation copied`, description: 'Citation copied to clipboard.' });
    } catch {
      toast({ title: 'Copy failed', description: 'Could not access clipboard.', variant: 'destructive' });
    }
  };

  if (!entry) {
    return (
      <div className="py-12 sm:py-20 px-4 section-py">
        <div className="max-w-3xl mx-auto section-px text-center">
          {loaded ? (
            <>
              <BookOpen className="w-12 h-12 mx-auto mb-4 text-muted-foreground opacity-40" />
              <h1 className="text-display-md font-bold mb-3">Publication not found</h1>
              <p className="text-muted-foreground mb-6">This paper may have been removed or the link is wrong.</p>
              <Link to="/publications" className="inline-flex items-center gap-2 text-gold hover:underline">
                <ArrowLeft className="w-4 h-4" /> Back to Publications
              </Link>
            </>
          ) : (
            <p className="text-muted-foreground">Loading…</p>
          )}
        </div>
      </div>
    );
  }

  const { pub } = entry;
  const doiUrl = pub.doi ? `https://doi.org/${pub.doi}` : '';
  const readUrl = doiUrl || pub.download || '';
  const apa = formatApaCitation(pub);
  const bibtex = formatBibtexCitation(pub);

  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-3xl mx-auto section-px space-y-8">
        <Link to="/publications" className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-gold transition-colors">
          <ArrowLeft className="w-4 h-4" /> Back to Publications
        </Link>

        <article className="bg-card border border-border rounded-2xl p-6 sm:p-10">
          <div className="flex flex-wrap items-center gap-1.5 mb-3">
            <span className="text-sm text-muted-foreground font-mono">{pub.year}</span>
            <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-gold/10 text-gold font-medium tracking-wide uppercase">{pub.tag}</span>
          </div>

          <h1 className="font-heading text-2xl sm:text-3xl font-bold leading-tight mb-4">{pub.title}</h1>
          <p className="text-sm sm:text-base text-foreground/90 mb-2">{renderAuthors(pub.authors)}</p>
          <p className="text-sm text-muted-foreground italic">
            {pub.journal}
            {pub.volume ? `, ${pub.volume}` : ''}
            {pub.pages ? `, pp. ${pub.pages}` : ''}
          </p>

          <div className="flex flex-wrap items-center gap-2 mt-6">
            {readUrl && (
              <a
                href={readUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-sm px-4 py-2 bg-gold text-background rounded-lg font-medium hover:bg-gold/90 transition-colors"
              >
                <BookOpen className="w-4 h-4" /> Read the paper
              </a>
            )}
            {doiUrl && (
              <a
                href={doiUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-sm px-3 py-2 border border-border rounded-lg text-muted-foreground hover:text-gold hover:border-gold/40 transition-colors"
              >
                <ExternalLink className="w-4 h-4" /> DOI
              </a>
            )}
            {pub.download && (
              <a
                href={pub.download}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-sm px-3 py-2 bg-gold/10 text-gold rounded-lg hover:bg-gold/20 transition-colors"
              >
                <Download className="w-4 h-4" /> PDF
              </a>
            )}
          </div>

          {pub.doi && (
            <p className="mt-4 text-xs sm:text-sm text-muted-foreground break-all">
              DOI: <a href={doiUrl} target="_blank" rel="noopener noreferrer" className="text-gold hover:underline">{pub.doi}</a>
            </p>
          )}

          {pub.abstract && (
            <section className="mt-8">
              <h2 className="font-heading text-lg font-bold mb-2">Abstract</h2>
              <p className="text-sm sm:text-base text-foreground/90 leading-relaxed whitespace-pre-line">{pub.abstract}</p>
            </section>
          )}

          <section className="mt-8">
            <h2 className="font-heading text-lg font-bold mb-2">How to cite</h2>
            <p className="text-sm text-foreground/90 leading-relaxed break-words">{apa}</p>
            <div className="flex flex-wrap items-center gap-2 mt-3">
              <button
                type="button"
                onClick={() => copyCitation(apa, 'APA')}
                className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 border border-border rounded-lg text-muted-foreground hover:text-foreground hover:border-gold/40 transition-colors"
              >
                <Copy className="w-3.5 h-3.5" /> Copy APA
              </button>
              <button
                type="button"
                onClick={() => copyCitation(bibtex, 'BibTeX')}
                className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 border border-border rounded-lg text-muted-foreground hover:text-foreground hover:border-gold/40 transition-colors"
              >
                <Copy className="w-3.5 h-3.5" /> Copy BibTeX
              </button>
            </div>
          </section>
        </article>
      </div>
    </div>
  );
}
