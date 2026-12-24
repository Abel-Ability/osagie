import React, { useState, useMemo, useEffect } from 'react';
import { publications, researchAreas } from '@/lib/publications-data';
import { fetchCmsPublications } from '@/lib/cms-client';
import { Search, Download, ChevronDown, ChevronUp, BookOpen, Filter, Copy } from 'lucide-react';
import { useToast } from '@/components/ui/use-toast';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import SectionHeading from '@/components/shared/SectionHeading';
import { useScrollReveal } from '@/hooks/useScrollReveal';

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

export default function Publications() {
  const { toast } = useToast();
  const [search, setSearch] = useState('');
  const [yearFilter, setYearFilter] = useState('All');
  const [areaFilter, setAreaFilter] = useState('All');
  const [sortBy, setSortBy] = useState('newest');
  const [expandedId, setExpandedId] = useState(null);
  const [pubs, setPubs] = useState([...publications].sort((a, b) => b.year - a.year));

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
      <div className="max-w-5xl mx-auto section-px">
        <SectionHeading title="Publications" subtitle="Peer-reviewed research across geophysics, GIS, and educational technology" />

        {/* Filters */}
        <div className="bg-card border border-border rounded-xl p-4 sm:p-6 mb-6 space-y-4">
          <div className="flex items-center gap-2 text-sm text-muted-foreground mb-2">
            <Filter className="w-4 h-4" />
            <span>{filtered.length} publication{filtered.length !== 1 ? 's' : ''} found</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="relative sm:col-span-2 lg:col-span-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                value={search}
                onChange={e => { setSearch(e.target.value); setPage(1); }}
                placeholder="Search publications..."
                className="pl-9"
              />
            </div>
            <Select value={yearFilter} onValueChange={v => { setYearFilter(v); setPage(1); }}>
              <SelectTrigger><SelectValue placeholder="Year" /></SelectTrigger>
              <SelectContent>
                {years.map(y => <SelectItem key={y} value={y}>{y === 'All' ? 'All Years' : y}</SelectItem>)}
              </SelectContent>
            </Select>
            <Select value={areaFilter} onValueChange={v => { setAreaFilter(v); setPage(1); }}>
              <SelectTrigger><SelectValue placeholder="Research Area" /></SelectTrigger>
              <SelectContent>
                {researchAreas.map(a => <SelectItem key={a} value={a}>{a}</SelectItem>)}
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

        {/* Publication Cards */}
        <div className="space-y-2">
          {filtered.map(pub => (
            <PublicationCard key={pub.id} pub={pub} expandedId={expandedId} setExpandedId={setExpandedId} />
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
  );
}

function PublicationCard({ pub, expandedId, setExpandedId }) {
  const { ref, isVisible } = useScrollReveal();
  return (
    <div
      ref={ref}
      className={`bg-card border border-b border-border/50 p-2 sm:p-3 hover:bg-muted/50 transition-colors ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-6'
      } transition-all duration-700`}
    >
      <div className="flex flex-wrap items-start gap-1 mb-1">
        <span className="text-[16px] text-muted-foreground font-mono">{pub.year}</span>
        <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-gold/10 text-gold font-medium tracking-wide uppercase">{pub.tag}</span>
      </div>
      <h3 className="font-heading text-xl font-semibold leading-tight mb-1">{pub.title}</h3>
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
      
      {/* Abstract toggle */}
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
        <a
          href={pub.download}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-0.5 text-[13px] px-2 py-1 bg-gold/10 text-gold rounded-sm hover:bg-gold/20 transition-colors hover-scale"
        >
          <Download className="w-2.5 h-2.5" /> PDF
        </a>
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