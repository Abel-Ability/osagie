import React from 'react';
import { useAnimatedCounter } from '@/hooks/useAnimatedCounter';
import { GraduationCap, BookOpen, Code2, Globe } from 'lucide-react';
import { useTextMap } from '@/lib/cms-client';
import { DEFAULT_STATS_TEXT } from '@/lib/site-content-defaults';
import { useScrollReveal } from '@/hooks/useScrollReveal';

const ICONS = [GraduationCap, BookOpen, Code2, Globe];

function StatItem({ icon: Icon, value, suffix, label }) {
  const { count, ref } = useAnimatedCounter(value);
  const { ref: revealRef, isVisible } = useScrollReveal();
  return (
    <div ref={el => { ref.current = el; revealRef.current = el; }} className={`card-clean p-4 text-center flex flex-col items-center ${
      isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
    } transition-all duration-700`}>
      <Icon className="w-6 h-6 text-gold mb-2" />
      <div className="text-display-md font-bold">
        {count}<span className="text-gold">{suffix}</span>
      </div>
      <p className="text-caption mt-1">{label}</p>
    </div>
  );
}

/** One card per line: Value | Suffix | Label */
function parseStats(raw) {
  const lines = String(raw || '').split('\n').map(line => line.trim()).filter(Boolean);
  return lines.map(line => {
    const [value, suffix, ...rest] = line.split('|').map(part => part.trim());
    return {
      value: parseInt(value, 10) || 0,
      suffix: suffix || '',
      label: rest.join(' ').trim(),
    };
  });
}

export default function StatsBar() {
  const { values } = useTextMap('home', 'stats', { items: DEFAULT_STATS_TEXT });
  const stats = parseStats(values.items || DEFAULT_STATS_TEXT);

  return (
    <section className="bg-card border-y border-border section-py">
      <div className="max-w-5xl mx-auto section-px">
        <div className={`grid grid-cols-2 ${stats.length >= 4 ? 'md:grid-cols-4' : 'md:grid-cols-3'} gap-px bg-border`}>
          {stats.map((stat, index) => (
            <StatItem
              key={`${stat.label}-${index}`}
              icon={ICONS[index % ICONS.length]}
              value={stat.value}
              suffix={stat.suffix}
              label={stat.label}
            />
          ))}
        </div>
      </div>
    </section>
  );
}
