import React, { useState, useMemo, useEffect } from 'react';
import { publications, researchAreas } from '@/lib/publications-data';
import { fetchCmsPublications, useSiteContent } from '@/lib/cms-client';
import { DEFAULT_HERO, DEFAULT_ABOUT, DEFAULT_CONTACT } from '@/lib/site-content-defaults';
import abelPortrait from '@/assets/Abel_Osagie.jpeg';
import AcademicProfileLinks from '@/components/shared/AcademicProfileLinks';
import { Search, Download, ChevronDown, ChevronUp, BookOpen, Filter, Copy, RotateCcw, Mail } from 'lucide-react';
import { useToast } from '@/components/ui/use-toast';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useScrollReveal } from '@/hooks/useScrollReveal';

const OWN_NAME_RE = /(Abel[^,;&]*?Osagie|Osagie\s+Abel(?:\s+Uyimwen|\s+[AU]\.?\s*[AU]\.?)?|Osagie\s+[AU]\.?\s*[AU]\.?)/i;

const AREA_COLORS = {
  'Seismology': '#1f4e63',
  'GIS/Remote Sensing': '#b4532a',
  'Hydrogeophysics': '#5c7f6e',
  'Potential Field Methods': '#8a6d2b',
  'Educational Technology': '#6b5b95',
  'Other': '#8b8b8b',
};

function formatApaCitation(pub) {
  const parts = [`${pub.authors} (${pub.year}). ${pub.title}.`];
  let venue = pub.journal;
  if (pub.volume) venue += `, ${pub.volume}`;
  if (pub.pages) venue += `, ${pub.pages}`;
  parts.push(`${venue}.`);
  if (pub.doi) parts.push(`https://doi.org/${pub.doi}`);
  return parts.join(' ');
}

function formatBibtexCitation(pub) {
  const firstAuthor = (pub.authors.split(/[,;&]/)[0] || 'author').trim().split(/\s+/).pop().replace(/[^a-zA-Z]/g, '').toLowerCase() || 'ref';
  const key = `${firstAuthor}${pub.year}_${pub.id}`;
  const fields = [
    `  author = {${pub.authors}},`,
    `  title = {${pub.title}},`,
    `  journal = {${pub.journal}},`,
    `  year = {${pub.year}},`,
  ];
  if (pub.volume) fields.push(`  volume = {${pub.volume}},`);
  if (pub.pages) fields.push(`  pages = {${pub.pages}},`);
  if (pub.doi) fields.push(`  doi = {${pub.doi}},`);
  return `@article{${key},\n${fields.join('\n')}\n}`;
}

function renderAuthors(authors) {
  const text = String(authors || '');
  return text.split(new RegExp(`(${OWN_NAME_RE.source})`, 'gi')).map((part, i) =>
    OWN_NAME_RE.test(part) ? (
      <strong key={i} className="font-semibold text-foreground">{part}</strong>
    ) : (
      <React.Fragment key={i}>{part}</React.Fragment>
    )
  );
}

function isLeadAuthor(pub) {
  const firstAuthor = String(pub.authors || '').split(/\s*(?:,|;|&|\band\b)\s*/i)[0];
  return OWN_NAME_RE.test(firstAuthor);
}

function downloadBibtex(items) {
  const content = items.map(formatBibtexCitation).join('\n\n');
  const blob = new Blob([content], { type: 'application/x-bibtex;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'publications.bib';
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export default function Publications() {
  const { toast } = useToast();
  const [search, setSearch] = useState('');
  const [yearFilter, setYearFilter] = useState('All');
  const [areaFilter, setAreaFilter] = useState('All');
  const [sortBy, setSortBy] = useState('newest');
  const [expandedId, setExpandedId] = useState(null);
  const [pubs, setPubs] = useState([...publications].sort((a, b) => b.year - a.year));

  const { data: heroContent } = useSiteContent('home', 'hero');
  const { data: aboutContent } = useSiteContent('about', '');
  const { data: contactContent } = useSiteContent('contact');

  const siteName = heroContent.siteName || DEFAULT_HERO.siteName;
  const institution = contactContent.institution || heroContent.institution || DEFAULT_HERO.institution;
  const email = contactContent.email || DEFAULT_CONTACT.email;
  const teachingDescription = aboutContent.teachingDescription || DEFAULT_ABOUT.teachingDescription;
  const nameMatch = siteName.match(/^(.*?)(OSAGIE)(.*)$/i);

  useEffect(() => {
    let active = true;
    fetchCmsPublications().then(items => {
      if (active) setPubs([...items].sort((a, b) => b.year - a.year));
    });
    return () => { active = false; };
  }, []);

  const years = useMemo(() => {
    const y = [...new Set(pubs.map(p => p.year))].sort((a, b) => b - a);
    return ['All', ...y.map(String)];
  }, [pubs]);

  const yearRange = useMemo(() => {
    const numeric = pubs.map(p => p.year).filter(y => Number.isFinite(y));
    if (!numeric.length) return `${new Date().getFullYear()}`;
    const min = Math.min(...numeric);
    const max = Math.max(...numeric);
    return min === max ? `${min}` : `${min}–${max}`;
  }, [pubs]);

  const areaCounts = useMemo(() => {
    const counts = {};
    pubs.forEach(p => { counts[p.tag] = (counts[p.tag] || 0) + 1; });
    return counts;
  }, [pubs]);

  const yearCounts = useMemo(() => {
    const counts = {};
    pubs.forEach(p => { counts[String(p.year)] = (counts[String(p.year)] || 0) + 1; });
    return counts;
  }, [pubs]);

  const maxYearCount = useMemo(() => Math.max(1, ...Object.values(yearCounts)), [yearCounts]);

  const filtered = useMemo(() => {
    let result = [...pubs];
    if (search) {
      const q = search.toLowerCase();
      result = result.filter(p =>
        p.title.toLowerCase().includes(q) ||
        p.authors.toLowerCase().includes(q) ||
        p.journal.toLowerCase().includes(q) ||
        p.tag.toLowerCase().includes(q)
      );
    }
    if (yearFilter !== 'All') result = result.filter(p => String(p.year) === yearFilter);
    if (areaFilter !== 'All') result = result.filter(p => p.tag === areaFilter);
    result.sort((a, b) => sortBy === 'newest' ? b.year - a.year : a.year - b.year);
    return result;
  }, [search, yearFilter, areaFilter, sortBy, pubs]);

  const grouped = useMemo(() => {
    const groups = [];
    filtered.forEach(pub => {
      const last = groups[groups.length - 1];
      if (last && last.year === pub.year) last.items.push(pub);
      else groups.push({ year: pub.year, items: [pub] });
    });
    return groups;
  }, [filtered]);

  const hasFilters = Boolean(search) || yearFilter !== 'All' || areaFilter !== 'All' || sortBy !== 'newest';

  const resetFilters = () => {
    setSearch('');
    setYearFilter('All');
    setAreaFilter('All');
    setSortBy('newest');
  };

  const copyCitation = async (text, label) => {
    try {
      await navigator.clipboard.writeText(text);
      toast({ title: `${label} citation copied`, description: 'Citation copied to clipboard.' });
    } catch {
      toast({ title: 'Copy failed', description: 'Could not access clipboard.', variant: 'destructive' });
    }
  };

  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-6xl mx-auto section-px space-y-8">
        <header className="relative overflow-hidden rounded-2xl border border-border bg-card px-6 py-10 sm:px-10 sm:py-14 text-center">
          <div className="absolute inset-0 opacity-25" style={{ backgroundImage: 'radial-gradient(ellipse 70% 60% at 50% 20%, hsl(var(--gold) / 0.25), transparent 70%)' }} />
          <div className="relative">
            <h1 className="text-display-lg font-bold mb-3">Publications</h1>
            <p className="text-sm sm:text-base text-muted-foreground max-w-2xl mx-auto">
              {pubs.length} papers, {yearRange}. Filter by research area or year, or search for a title, journal or co-author.
            </p>
            <div className="mt-4 h-1 w-20 bg-gold rounded-full mx-auto" />
          </div>
        </header>

        <section className="bg-card border border-border rounded-2xl p-5 sm:p-7 flex flex-col sm:flex-row items-center sm:items-start gap-5">
          <img
            src={abelPortrait}
            alt={siteName}
            className="w-28 h-28 sm:w-32 sm:h-32 rounded-full object-cover border-4 border-gold/30 shadow-lg shrink-0"
          />
          <div className="flex-1 text-center sm:text-left min-w-0">
            <h2 className="font-heading text-xl sm:text-2xl font-bold">
              {nameMatch ? (
                <>
                  {nameMatch[1]}
                  <span className="text-gold">{nameMatch[2]}</span>
                  {nameMatch[3]}
                </>
              ) : (
                siteName
              )}
            </h2>
            <p className="text-sm text-muted-foreground mt-1">{institution}</p>
            <p className="text-sm text-muted-foreground leading-relaxed mt-2 line-clamp-2">{teachingDescription}</p>
            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-4 mt-3">
              <a href={`mailto:${email}`} className="inline-flex items-center gap-1.5 text-sm text-gold hover:underline">
                <Mail className="w-4 h-4" /> {email}
              </a>
            </div>
            <div className="mt-4">
              <AcademicProfileLinks compact />
            </div>
          </div>
        </section>

        <div className="flex flex-col lg:flex-row gap-6 items-start">
          <aside aria-label="Research area statistics" className="w-full lg:w-64 shrink-0 lg:sticky lg:top-20 space-y-4">
            <div className="bg-card border border-border rounded-xl p-4 sm:p-5">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Research area</span>
                <span className="text-xs text-muted-foreground">{pubs.length} papers</span>
              </div>
              <div className="space-y-1">
                {['All', ...researchAreas.filter(a => a !== 'All')].map(area => {
                  const count = area === 'All' ? pubs.length : (areaCounts[area] || 0);
                  const active = areaFilter === area;
                  return (
                    <button
                      key={area}
                      type="button"
                      onClick={() => setAreaFilter(area)}
                      className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-sm text-left transition-colors ${
                        active ? 'bg-gold/15 text-gold font-semibold' : 'text-foreground/90 hover:bg-muted'
                      }`}
                    >
                      <span
                        className="w-3 h-3 rounded-sm shrink-0"
                        style={{ backgroundColor: area === 'All' ? 'hsl(var(--gold))' : (AREA_COLORS[area] || '#8b8b8b') }}
                      />
                      <span className="flex-1 truncate">{area === 'All' ? 'All areas' : area}</span>
                      <span className={`text-xs tabular-nums ${active ? 'text-gold' : 'text-muted-foreground'}`}>{count}</span>
                    </button>
                  );
                })}
              </div>
              <div className="mt-5 pt-4 border-t border-border">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">By year</span>
                  <button type="button" onClick={() => setYearFilter('All')} className="text-xs text-gold hover:underline">All</button>
                </div>
                <div className="flex items-end gap-1 h-16">
                  {years.filter(y => y !== 'All').reverse().map(y => {
                    const count = yearCounts[y] || 0;
                    const active = yearFilter === y;
                    return (
                      <button
                        key={y}
                        type="button"
                        onClick={() => setYearFilter(yearFilter === y ? 'All' : y)}
                        title={`${y}: ${count} paper${count !== 1 ? 's' : ''}`}
                        aria-label={`${y}: ${count} papers`}
                        className="flex-1 h-full flex items-end"
                      >
                        <span
                          className={`w-full rounded-t-sm transition-all ${active ? 'bg-gold' : 'bg-gold/40 hover:bg-gold/70'}`}
                          style={{ height: `${Math.max(6, (count / maxYearCount) * 100)}%` }}
                        />
                      </button>
                    );
                  })}
                </div>
                <div className="flex justify-between text-[11px] text-muted-foreground mt-1">
                  <span>{years[years.length - 1]}</span>
                  <span>{years[1]}</span>
                </div>
              </div>
            </div>
          </aside>

          <div className="flex-1 min-w-0 space-y-6">
            <div className="bg-card border border-border rounded-xl p-4 sm:p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <Filter className="w-4 h-4" />
                  <span>{filtered.length} of {pubs.length} papers</span>
                </div>
                <div className="flex items-center gap-2">
                  {hasFilters && (
                    <button
                      type="button"
                      onClick={resetFilters}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium border border-border rounded-lg hover:border-gold/40 hover:text-gold transition-colors"
                    >
                      <RotateCcw className="w-3.5 h-3.5" /> Reset
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={!filtered.length}
                    onClick={() => downloadBibtex(filtered)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-gold/10 text-gold rounded-lg hover:bg-gold/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                  >
                    <Download className="w-3.5 h-3.5" /> Download .bib
                  </button>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <Input
                    value={search}
                    onChange={e => setSearch(e.target.value)}
                    placeholder="Search publications..."
                    className="pl-9"
                  />
                </div>
                <Select value={yearFilter} onValueChange={setYearFilter}>
                  <SelectTrigger><SelectValue placeholder="Year" /></SelectTrigger>
                  <SelectContent>
                    {years.map(y => <SelectItem key={y} value={y}>{y === 'All' ? 'All Years' : y}</SelectItem>)}
                  </SelectContent>
                </Select>
                <Select value={sortBy} onValueChange={setSortBy}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="newest">Newest First</SelectItem>
                    <SelectItem value="oldest">Oldest First</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="relative space-y-8">
          {grouped.map(group => (
            <section key={group.year} className="relative pl-6 sm:pl-8 border-l-2 border-gold/20">
              <span className="absolute -left-[7px] top-2.5 w-3 h-3 rounded-full bg-gold ring-4 ring-background" />
              <div className="sticky top-16 z-10 flex items-center gap-3 bg-background/95 backdrop-blur py-1.5">
                <h2 className="font-heading text-xl sm:text-2xl font-bold">{group.year}</h2>
                <span className="text-xs text-muted-foreground">
                  {group.items.length} paper{group.items.length !== 1 ? 's' : ''}
                </span>
              </div>
              <div className="mt-3 space-y-2">
                {group.items.map(pub => (
                  <PublicationCard
                    key={pub.id}
                    pub={pub}
                    expandedId={expandedId}
                    setExpandedId={setExpandedId}
                    copyCitation={copyCitation}
                  />
                ))}
              </div>
            </section>
          ))}
        </div>

            {filtered.length === 0 && (
              <div className="text-center py-16 text-muted-foreground">
                <BookOpen className="w-12 h-12 mx-auto mb-4 opacity-30" />
                <p>No publications match your search criteria.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function PublicationCard({ pub, expandedId, setExpandedId, copyCitation }) {
  const { ref, isVisible } = useScrollReveal();
  const lead = isLeadAuthor(pub);
  return (
    <div
      ref={ref}
      className={`bg-card border border-b border-border/50 p-3 sm:p-4 hover:bg-muted/50 transition-colors ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-6'
      } transition-all duration-700`}
    >
      <div className="flex flex-wrap items-center gap-1.5 mb-1">
        <span className="text-[16px] text-muted-foreground font-mono">{pub.year}</span>
        <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-gold/10 text-gold font-medium tracking-wide uppercase">{pub.tag}</span>
        {lead && (
          <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-primary/10 text-primary font-medium tracking-wide uppercase">
            Lead author
          </span>
        )}
      </div>
      <h3 className="font-heading text-xl font-semibold leading-tight mb-1">{pub.title}</h3>
      <p className="text-sm text-foreground/90 mb-1">{renderAuthors(pub.authors)}</p>
      <p className="text-[0.875rem] text-muted-foreground italic mb-1">
        {pub.journal}
        {pub.volume ? `, ${pub.volume}` : ''}
        {pub.pages ? `, pp. ${pub.pages}` : ''}
      </p>
      {pub.doi && (
        <a href={`https://doi.org/${pub.doi}`} target="_blank" rel="noopener noreferrer" className="text-[13px] text-gold hover:underline inline-block mb-1 hover-scale">
          DOI: {pub.doi}
        </a>
      )}

      <button
        onClick={() => setExpandedId(expandedId === pub.id ? null : pub.id)}
        className="text-[13px] text-muted-foreground hover:text-foreground inline-flex items-center gap-1 mb-1 hover-scale"
      >
        {expandedId === pub.id ? <ChevronUp className="w-2.5 h-2.5" /> : <ChevronDown className="w-2.5 h-2.5" />}
        {expandedId === pub.id ? 'Hide Abstract' : 'Show Abstract'}
      </button>
      {expandedId === pub.id && (
        <p className="text-xs text-muted-foreground bg-muted/50 p-2 rounded-lg mb-1">
          {pub.abstract}
        </p>
      )}

      <div className="flex flex-wrap items-center gap-1">
        {pub.download && (
          <a
            href={pub.download}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-0.5 text-[13px] px-2 py-1 bg-gold/10 text-gold rounded-sm hover:bg-gold/20 transition-colors hover-scale"
          >
            <Download className="w-2.5 h-2.5" /> PDF
          </a>
        )}
        <button
          type="button"
          onClick={() => copyCitation(formatApaCitation(pub), 'APA')}
          className="inline-flex items-center gap-0.5 text-[13px] px-2 py-1 border border-border rounded-sm text-muted-foreground hover:text-foreground hover:border-gold/40 transition-colors hover-scale"
        >
          <Copy className="w-2.5 h-2.5" /> APA
        </button>
        <button
          type="button"
          onClick={() => copyCitation(formatBibtexCitation(pub), 'BibTeX')}
          className="inline-flex items-center gap-0.5 text-[13px] px-2 py-1 border border-border rounded-sm text-muted-foreground hover:text-foreground hover:border-gold/40 transition-colors hover-scale"
        >
          <Copy className="w-2.5 h-2.5" /> BibTeX
        </button>
      </div>
    </div>
  );
}
