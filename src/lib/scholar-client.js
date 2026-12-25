import { adminRequest } from './admin-auth';

const CACHE_KEY = 'osagie_scholar_metrics';
const CACHE_TTL = 1000 * 60 * 60 * 6;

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

export async function fetchScholarMetrics() {
  try {
    const cached = JSON.parse(localStorage.getItem(CACHE_KEY) || 'null');
    if (cached?.data?.byYear?.length && Date.now() - cached.at < CACHE_TTL) {
      return cached.data;
    }
  } catch {}

  try {
    const res = await adminRequest('scholarMetrics');
    if (res?.data?.byYear?.length) {
      try {
        localStorage.setItem(CACHE_KEY, JSON.stringify({ at: Date.now(), data: res.data }));
      } catch {}
      return res.data;
    }
  } catch {}

  return SCHOLAR_FALLBACK;
}
