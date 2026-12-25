import { fetchCmsSiteContent } from './cms-client';

export const SCHOLAR_FALLBACK = {
  citations: 126,
  hIndex: 6,
  i10Index: 4,
  byYear: [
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
  ],
};

function parseByYear(raw) {
  const pairs = String(raw || '')
    .split(';')
    .map(part => part.trim().match(/^(\d{4})\s*:\s*(\d+)$/))
    .filter(Boolean)
    .map(m => ({ year: parseInt(m[1], 10), count: parseInt(m[2], 10) }));
  return pairs.sort((a, b) => a.year - b.year);
}

export async function fetchScholarMetrics() {
  try {
    const items = await fetchCmsSiteContent({ page: 'publications', section: 'scholar' });
    const map = {};
    items.forEach(item => { map[item.label] = item.value; });
    const byYear = parseByYear(map.byYear);
    if (byYear.length === 0 && !map.citations && !map.hIndex) return SCHOLAR_FALLBACK;
    return {
      citations: parseInt(map.citations, 10) || SCHOLAR_FALLBACK.citations,
      hIndex: parseInt(map.hIndex, 10) || SCHOLAR_FALLBACK.hIndex,
      i10Index: parseInt(map.i10Index, 10) || SCHOLAR_FALLBACK.i10Index,
      byYear: byYear.length ? byYear : SCHOLAR_FALLBACK.byYear,
    };
  } catch {
    return SCHOLAR_FALLBACK;
  }
}
