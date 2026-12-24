import { ADMIN_API_URL } from '@/lib/admin-config';
import {
  publications as localPublications,
  softwareTools as localSoftwareTools,
  tutorialVideos as localTutorialVideos,
  galleryImages as localGalleryImages,
  trainingProgrammes as localTrainingProgrammes,
} from '@/lib/publications-data';

const CACHE_PREFIX = 'osagie_cms_';
const CACHE_TTL_MS = 10 * 60 * 1000;
const SLOW_FETCH_MS = 3000;

const TAB_LOCAL_FALLBACKS = {
  Announcements: [],
  Software_Tools: localSoftwareTools,
  Tutorial_Videos: localTutorialVideos,
  Publications: localPublications,
  Gallery: localGalleryImages,
  Training: localTrainingProgrammes,
  Admin_Apps: [],
};

export const CMS_TABS = Object.keys(TAB_LOCAL_FALLBACKS);

export function cmsCacheKey(tab) {
  return CACHE_PREFIX + tab;
}

export function getCachedCms(tab) {
  try {
    const raw = localStorage.getItem(cmsCacheKey(tab));
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || !parsed.data) return null;
    if (Date.now() - parsed.ts > CACHE_TTL_MS) return null;
    return parsed.data;
  } catch {
    return null;
  }
}

export function setCachedCms(tab, data) {
  try {
    localStorage.setItem(cmsCacheKey(tab), JSON.stringify({ data, ts: Date.now() }));
  } catch {}
}

/**
 * @param {string} tab
 * @param {{ signal?: AbortSignal | undefined, timeoutMs?: number } | undefined} options
 */
export async function fetchCmsTab(tab, { signal, timeoutMs = SLOW_FETCH_MS } = {}) {  const cached = getCachedCms(tab);

  const controller = new AbortController();
  const abort = () => controller.abort();
  if (signal) signal.addEventListener('abort', abort);

  const timeoutId = setTimeout(abort, timeoutMs);

  const fetchPromise = (async () => {
    const res = await fetch(ADMIN_API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain;charset=utf-8' },
      body: JSON.stringify({ action: 'cmsList', tab }),
      signal: controller.signal,
    });
    if (!res.ok) throw new Error('CMS request failed.');
    const data = await res.json();
    if (!data?.success) throw new Error(data?.message || 'CMS request failed.');
    const items = data.items || [];
    setCachedCms(tab, items);
    return items;
  })();

  try {
    return await fetchPromise;
  } catch (err) {
    if (cached) return cached;
    return TAB_LOCAL_FALLBACKS[tab] || [];
  } finally {
    clearTimeout(timeoutId);
    if (signal) signal.removeEventListener('abort', abort);
  }
}

export async function fetchAllCms() {
  const results = {};
  await Promise.all(CMS_TABS.map(tab =>
    fetchCmsTab(tab).then(items => { results[tab] = items; })
  ));
  return results;
}

export function isActive(item) {
  return item.Active === 'yes' || item.active === 'yes' || item.Active === true || item.active === true || item.Active === undefined || item.active === undefined;
}

export function normalizeSoftwareTool(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    name: item.Title || item.title || '',
    url: item.URL || item.url || '',
    description: item.Content || item.content || '',
    features: item.Notes ? String(item.Notes).split(/[;,|]/).map(s => s.trim()).filter(Boolean) : [],
    videoUrl: item.Image || item.image || '',
    active: isActive(item),
  };
}

export function normalizeTutorialVideo(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    title: item.Title || item.title || '',
    url: item.URL || item.url || '',
    active: isActive(item),
  };
}

export function normalizeGalleryImage(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    title: item.Title || item.title || '',
    src: item.URL || item.url || '',
    category: item.Category || item.category || 'Other',
    subcategory: item.Notes || item.notes || '',
    active: isActive(item),
  };
}

export function normalizeTrainingProgramme(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    title: item.Title || item.title || '',
    description: item.Content || item.content || '',
    duration: item.Notes || item.notes || '2–3 weeks',
    active: isActive(item),
  };
}

export function normalizePublication(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    title: item.Title || item.title || '',
    authors: item.Authors || item.notes || '',
    journal: item.Journal || item.journal || '',
    volume: '',
    pages: '',
    year: parseInt(item.Year || item.year, 10) || new Date().getFullYear(),
    doi: '',
    download: item.URL || item.url || '',
    tag: item.Category || item.category || 'Other',
    abstract: item.Abstract || item.content || item.description || '',
    active: isActive(item),
  };
}

export function fetchCmsSoftwareTools() {
  return fetchCmsTab('Software_Tools').then(items =>
    items.filter(isActive).map(normalizeSoftwareTool)
  );
}

export function fetchCmsTutorialVideos() {
  return fetchCmsTab('Tutorial_Videos').then(items =>
    items.filter(isActive).map(normalizeTutorialVideo)
  );
}

export function fetchCmsGallery() {
  return fetchCmsTab('Gallery').then(items =>
    items.filter(isActive).map(normalizeGalleryImage)
  );
}

export function fetchCmsTraining() {
  return fetchCmsTab('Training').then(items =>
    items.filter(isActive).map(normalizeTrainingProgramme)
  );
}

export function fetchCmsPublications() {
  return fetchCmsTab('Publications').then(items =>
    items.filter(isActive).map(normalizePublication)
  );
}
