import React from 'react';
import { useAnimatedCounter } from '@/hooks/useAnimatedCounter';
import { GraduationCap, BookOpen, Code2, Globe } from 'lucide-react';
import { useSiteContent } from '@/lib/cms-client';
import { DEFAULT_STATS } from '@/lib/site-content-defaults';
import { useScrollReveal } from '@/hooks/useScrollReveal';

function StatItem({ icon: Icon, value, suffix, label }) {
  const { count, ref } = useAnimatedCounter(value);
  const { ref: revealRef, isVisible } = useScrollReveal();
  return (
    <div ref={el => { ref.current = el; revealRef.current = el; }} className={`bg-card flex flex-col items-center text-center px-3 py-5 ${
      isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
    } transition-all duration-700`}>
      <Icon className="w-6 h-6 text-gold mb-1.5" />
      <div className="font-heading text-2xl sm:text-3xl font-bold">
        {count}<span className="text-gold">{suffix}</span>
      </div>
      <p className="text-xs sm:text-sm text-muted-foreground mt-1">{label}</p>
    </div>
  );
}

export default function StatsBar() {
  const { data: statsContent } = useSiteContent('home', 'stats');

  const getStat = label => {
    const fallback = DEFAULT_STATS[label];
    const item = statsContent[label];
    const parts = item ? String(item).split('|') : [];
    return {
      value: parseInt(parts[0], 10) || parseInt(fallback.value, 10),
      suffix: parts[1] || fallback.suffix,
      label: parts[2] || fallback.label,
    };
  };

  const teaching = getStat('teachingYears');
  const publications = getStat('publicationsCount');
  const software = getStat('softwareToolsCount');
  const countries = getStat('countriesServed');

  return (
    <section className="bg-card border-y border-border">
      <div className="max-w-5xl mx-auto px-4 py-3 sm:py-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-px bg-border">
          <StatItem icon={GraduationCap} value={teaching.value} suffix={teaching.suffix} label={teaching.label} />
          <StatItem icon={BookOpen} value={publications.value} suffix={publications.suffix} label={publications.label} />
          <StatItem icon={Code2} value={software.value} suffix={software.suffix} label={software.label} />
          <StatItem icon={Globe} value={countries.value} suffix={countries.suffix} label={countries.label} />
        </div>
      </div>
    </section>
  );
}
