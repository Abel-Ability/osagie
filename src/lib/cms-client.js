import { ADMIN_API_URL } from '@/lib/admin-config';
import {
  publications as localPublications,
  softwareTools as localSoftwareTools,
  courseCodes as localCourseCodes,
  tutorialVideos as localTutorialVideos,
  galleryImages as localGalleryImages,
  trainingProgrammes as localTrainingProgrammes,
} from '@/lib/publications-data';
import { useState, useEffect } from 'react';

const CACHE_PREFIX = 'osagie_cms_';
const CACHE_TTL_MS = 10 * 60 * 1000;
const CACHE_TTL_BY_TAB = {
  Site_Content: 60 * 1000,
  About_Qualifications: 60 * 1000,
  About_Interests: 60 * 1000,
  About_Associations: 60 * 1000,
  Services: 60 * 1000,
  Courses: 60 * 1000,
};
const SLOW_FETCH_MS = 15000;

const TAB_LOCAL_FALLBACKS = {
  Announcements: [],
  Software_Tools: localSoftwareTools,
  Courses: localCourseCodes,
  Tutorial_Videos: localTutorialVideos,
  Publications: localPublications,
  Gallery: localGalleryImages,
  Training: localTrainingProgrammes,
  Admin_Apps: [],
  Site_Content: [],
  About_Qualifications: [],
  About_Interests: [],
  About_Associations: [],
  Services: [],
};

export function cmsCacheKey(tab) {
  return CACHE_PREFIX + tab;
}

export function getCachedCms(tab) {
  try {
    const raw = localStorage.getItem(cmsCacheKey(tab));
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || !parsed.data) return null;
    const ttl = CACHE_TTL_BY_TAB[tab] || CACHE_TTL_MS;
    if (Date.now() - parsed.ts > ttl) return null;
    return parsed.data;
  } catch {
    return null;
  }
}

export function clearCmsCache(tab) {
  try {
    if (tab) localStorage.removeItem(cmsCacheKey(tab));
    else CMS_TABS.forEach(t => localStorage.removeItem(cmsCacheKey(t)));
  } catch {}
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
  if (!item) return false;
  const value = item.Active !== undefined ? item.Active : item.active;
  if (value === undefined || value === null || value === '') return true;
  if (typeof value === 'boolean') return value;
  const text = String(value).trim().toLowerCase();
  return text === 'yes' || text === 'true' || text === '1';
}

/** Featured is opt-in: an empty or unknown value means no. */
export function isFeatured(item) {
  const value = item ? item.Featured : undefined;
  if (value === undefined || value === null || value === '') return false;
  if (typeof value === 'boolean') return value;
  const text = String(value).trim().toLowerCase();
  return text === 'yes' || text === 'true' || text === '1';
}

function splitList(raw) {
  return raw ? String(raw).split(/[;,|]/).map(s => s.trim()).filter(Boolean) : [];
}

export function normalizeSoftwareTool(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    name: item.Title || item.title || '',
    url: item.URL || item.url || '',
    description: item.Content || item.content || '',
    features: splitList(item.Notes),
    videoUrl: item.Image || item.image || '',
    featured: isFeatured(item),
    active: isActive(item),
  };
}

export function normalizeAdminApp(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    name: item.Title || item.title || '',
    description: item.Content || item.content || '',
    roles: splitList(item.Notes),
    url: item.URL || item.url || '',
    active: isActive(item),
  };
}

export function fetchCmsAdminApps() {
  return fetchCmsTab('Admin_Apps').then(items =>
    items.filter(isActive).map(normalizeAdminApp).filter(app => app.name && app.url)
  );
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
    featured: isFeatured(item),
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
    doi: item.DOI || item.doi || '',
    download: item.URL || item.url || '',
    tag: item.Category || item.category || 'Other',
    abstract: item.Abstract || item.content || item.description || '',
    featured: isFeatured(item),
    active: isActive(item),
  };
}

export function fetchCmsSoftwareTools() {
  return fetchCmsTab('Software_Tools').then(items =>
    items.filter(isActive).map(normalizeSoftwareTool)
  );
}

export function courseLevelFromCode(code) {
  const match = String(code || '').match(/(\d+)/);
  const number = match ? parseInt(match[1], 10) : 0;
  return number >= 800 ? 'Postgraduate' : 'Undergraduate';
}

export function normalizeCourseCode(item) {
  const code = item.Code || item.code || '';
  return {
    id: item.Id || item.id || String(code).replace(/\s+/g, '-').toLowerCase(),
    level: item.Level || item.level || courseLevelFromCode(code),
    code,
    title: item.Title || item.title || '',
    url: item.URL || item.url || '',
    active: isActive(item),
  };
}

export function fetchCmsCourseCodes() {
  return fetchCmsTab('Courses').then(items => {
    const list = items.map(normalizeCourseCode);
    return list.length > 0 ? list : localCourseCodes.map(normalizeCourseCode);
  });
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

export function normalizeSiteContent(item) {
  return {
    id: item.Id || String(item.Label || '').replace(/\s+/g, '-').toLowerCase(),
    page: item.Page || '',
    section: item.Section || '',
    label: item.Label || '',
    value: item.Value || '',
    active: isActive(item),
    order: parseInt(item.Order, 10) || 0,
  };
}

export function fetchCmsSiteContent({ page, section } = {}) {
  return fetchCmsTab('Site_Content').then(items => {
    let result = items.filter(isActive).map(normalizeSiteContent);
    if (page) result = result.filter(i => i.page === page);
    if (section) result = result.filter(i => i.section === section);
    return result.sort((a, b) => a.order - b.order);
  });
}

/** @returns {{ data: Record<string, any>, loaded: boolean }} */
export function useSiteContent(page, section) {
  /** @type {[Record<string, any>, any]} */
  const [data, setData] = useState({});
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    fetchCmsSiteContent({ page, section }).then(items => {
      if (active) {
        const map = {};
        items.forEach(item => {
          map[item.label] = item.value;
        });
        setData(map);
        setLoaded(true);
      }
    });
    return () => { active = false; };
  }, [page, section]);

  return { data, loaded };
}

/**
 * Site_Content rows for one page/section, merged over a defaults object.
 * An empty cell in the sheet keeps the default text.
 */
export function useTextMap(page, section, defaults) {
  const { data, loaded } = useSiteContent(page, section);
  const values = { ...defaults };
  Object.keys(defaults).forEach(key => {
    if (data[key]) values[key] = data[key];
  });
  return { values, loaded };
}

export function normalizeQualification(item) {
  return {
    id: item.Id || String(item.Degree || '').replace(/\s+/g, '-').toLowerCase(),
    degree: item.Degree || item.degree || '',
    field: item.Field || item.field || '',
    institution: item.Institution || item.institution || '',
    year: String(item.Year || item.year || ''),
    active: isActive(item),
  };
}

export function normalizeInterest(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    name: item.Title || item.title || '',
    description: item.Description || item.description || '',
    active: isActive(item),
  };
}

export function normalizeAssociation(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    name: item.Title || item.title || '',
    active: isActive(item),
  };
}

export function normalizeServiceCard(item) {
  return {
    id: item.Id || String(item.Title || '').replace(/\s+/g, '-').toLowerCase(),
    title: item.Title || item.title || '',
    description: item.Content || item.content || '',
    icon: item.Icon || item.icon || 'Globe',
    subservices: item.Notes ? String(item.Notes).split(';').map(s => s.trim()).filter(Boolean) : [],
    active: isActive(item),
  };
}

/**
 * Load a CMS list tab. Uses the local fallback when the tab has no active rows.
 * `normalize` and `fallback` must be stable references (module-level values).
 */
export function useCmsItems(tab, normalize, fallback) {
  const [items, setItems] = useState(fallback);

  useEffect(() => {
    let active = true;
    fetchCmsTab(tab).then(rows => {
      if (!active) return;
      const list = rows.filter(isActive).map(normalize);
      if (list.length > 0) setItems(list);
    });
    return () => { active = false; };
  }, [tab, normalize, fallback]);

  return items;
}

export const CMS_TABS = Object.keys(TAB_LOCAL_FALLBACKS);
