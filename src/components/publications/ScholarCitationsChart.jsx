import React, { useState, useEffect, useRef } from 'react';
import { SCHOLAR_FALLBACK } from '@/lib/scholar-client';

export default function ScholarCitationsChart({ byYear = SCHOLAR_FALLBACK.byYear }) {
  const [hovered, setHovered] = useState(null);
  const [visible, setVisible] = useState(false);
  const ref = useRef(null);
  const citationsByYear = byYear?.length ? byYear : SCHOLAR_FALLBACK.byYear;
  const maxCitations = Math.max(1, ...citationsByYear.map(d => d.count));
  const ticks = [maxCitations, Math.round(maxCitations / 2), 0];

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) { setVisible(true); obs.disconnect(); } },
      { threshold: 0.3 }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  return (
    <div ref={ref} className="bg-card border border-border rounded-xl p-4 sm:p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Citations per year</span>
        <span className="text-[10px] text-muted-foreground">Google Scholar</span>
      </div>
      <div className="flex items-end gap-1">
        <div className="w-4 shrink-0 h-28 flex flex-col justify-between text-[9px] text-muted-foreground/70 text-right tabular-nums">
          {ticks.map((tick, i) => <span key={i}>{tick}</span>)}
        </div>
        <div className="relative flex-1 h-28 border-b border-border">
          <div className="absolute inset-x-0 top-0 border-t border-dashed border-border/60" />
          <div className="absolute inset-x-0 top-1/2 border-t border-dashed border-border/60" />
          <div className="flex items-end justify-between h-full gap-[2px]">
            {citationsByYear.map(({ year, count }, i) => (
              <div
                key={year}
                className="relative flex-1 h-full flex items-end cursor-default"
                onMouseEnter={() => setHovered({ year, count })}
                onMouseLeave={() => setHovered(null)}
              >
                <div
                  className="w-full rounded-t-[1px] bg-[#777] hover:bg-gold transition-colors"
                  style={{
                    height: visible ? `${(count / maxCitations) * 100}%` : '0%',
                    transition: `height 0.8s cubic-bezier(0.22, 1, 0.36, 1) ${i * 0.06}s`,
                  }}
                />
                {hovered?.year === year && (
                  <div className="absolute -top-6 left-1/2 -translate-x-1/2 z-10 whitespace-nowrap text-[10px] px-1.5 py-0.5 rounded bg-background border border-border text-foreground shadow">
                    {year}: {count}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
      <div className="flex gap-[2px] mt-1 pl-5">
        {citationsByYear.map(({ year }) => (
          <span key={year} className="flex-1 text-center text-[8px] text-muted-foreground tabular-nums">
            '{String(year).slice(2)}
          </span>
        ))}
      </div>
    </div>
  );
}
