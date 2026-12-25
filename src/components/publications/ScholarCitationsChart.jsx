import React, { useState } from 'react';

const CITATIONS_BY_YEAR = [
  { year: 2013, count: 1 },
  { year: 2014, count: 1 },
  { year: 2015, count: 2 },
  { year: 2016, count: 2 },
  { year: 2017, count: 2 },
  { year: 2018, count: 4 },
  { year: 2019, count: 3 },
  { year: 2020, count: 5 },
  { year: 2021, count: 6 },
  { year: 2022, count: 15 },
  { year: 2023, count: 11 },
  { year: 2024, count: 14 },
  { year: 2025, count: 27 },
  { year: 2026, count: 30 },
];

const MAX_CITATIONS = 30;

export default function ScholarCitationsChart() {
  const [hovered, setHovered] = useState(null);

  return (
    <div className="bg-card border border-border rounded-xl p-4 sm:p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Citations per year</span>
        <span className="text-[10px] text-muted-foreground">Google Scholar</span>
      </div>
      <div className="flex items-end gap-1">
        <div className="w-4 shrink-0 h-28 flex flex-col justify-between text-[9px] text-muted-foreground/70 text-right tabular-nums">
          <span>30</span>
          <span>15</span>
          <span>0</span>
        </div>
        <div className="relative flex-1 h-28 border-b border-border">
          <div className="absolute inset-x-0 top-0 border-t border-dashed border-border/60" />
          <div className="absolute inset-x-0 top-1/2 border-t border-dashed border-border/60" />
          <div className="flex items-end justify-between h-full gap-[2px]">
            {CITATIONS_BY_YEAR.map(({ year, count }) => (
              <div
                key={year}
                className="relative flex-1 h-full flex items-end cursor-default"
                onMouseEnter={() => setHovered({ year, count })}
                onMouseLeave={() => setHovered(null)}
              >
                <div
                  className="w-full rounded-t-[1px] bg-[#777] hover:bg-gold transition-colors"
                  style={{ height: `${(count / MAX_CITATIONS) * 100}%` }}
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
        {CITATIONS_BY_YEAR.map(({ year }) => (
          <span key={year} className="flex-1 text-center text-[8px] text-muted-foreground tabular-nums">
            '{String(year).slice(2)}
          </span>
        ))}
      </div>
    </div>
  );
}
