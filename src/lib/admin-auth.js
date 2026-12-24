import {
  ADMIN_API_URL,
  ADMIN_SESSION_KEY,
  ADMIN_SESSION_DURATION,
} from './admin-config';
import { clearCmsCache } from './cms-client';

export async function adminRequest(action, payload = {}) {
  if (!ADMIN_API_URL) {
    throw new Error('Admin service URL is not configured.');
  }
  const response = await fetch(ADMIN_API_URL, {
    method: 'POST',
    redirect: 'follow',
    credentials: 'omit',
    headers: { 'Content-Type': 'text/plain;charset=utf-8' },
    body: JSON.stringify({ action, ...payload }),
  });
  if (!response.ok) throw new Error('Admin service is unavailable.');
  const data = await response.json();
  if (data?.error === 'SESSION_INVALID') clearAdminSession();
  return data;
}

const ADMIN_BROWSER_KEY = 'osagie_admin_browser';

export function isAdminBrowser() {
  try {
    if (localStorage.getItem(ADMIN_BROWSER_KEY)) return true;
  } catch {}
  return Boolean(getAdminSession());
}

export function createAdminSession(user) {
  try {
    localStorage.setItem(ADMIN_BROWSER_KEY, '1');
  } catch {}
  const session = {
    token: user.token,
    username: user.username,
    role: user.role,
    expiresAt: Date.now() + ADMIN_SESSION_DURATION,
  };
  try {
    sessionStorage.setItem(ADMIN_SESSION_KEY, JSON.stringify(session));
  } catch {}
  return session;
}

export function getAdminSession() {
  try {
    const raw = sessionStorage.getItem(ADMIN_SESSION_KEY);
    if (!raw) return null;
    const session = JSON.parse(raw);
    if (!session?.token || !session?.expiresAt || Date.now() > session.expiresAt) {
      clearAdminSession();
      return null;
    }
    return session;
  } catch {
    return null;
  }
}

export function clearAdminSession() {
  try {
    sessionStorage.removeItem(ADMIN_SESSION_KEY);
  } catch {}
}

export async function verifyAdmin(username, password) {
  const data = await adminRequest('authenticate', { username, password });
  if (!data?.success || !data?.token) {
    return { success: false, message: data?.message || 'Invalid username or password.' };
  }
  return createAdminSession(data);
}

export async function validateSession(token) {
  return adminRequest('validateSession', { token });
}

export async function logoutAdmin(token) {
  try {
    if (token) await adminRequest('logout', { token });
  } catch {}
  clearAdminSession();
}

export async function listAdminUsers(token) {
  return adminRequest('listUsers', { token });
}

export async function addAdminUser(token, payload) {
  return adminRequest('addUser', { token, ...payload });
}

export async function setAdminUserActive(token, username, active) {
  return adminRequest('setUserActive', { token, username, active });
}

export async function resetAdminUserPassword(token, username, newPassword) {
  return adminRequest('resetUserPassword', { token, username, newPassword });
}

export async function revokeAdminUserSessions(token, username) {
  return adminRequest('revokeUserSessions', { token, username });
}

export async function changeAdminPassword(token, currentPassword, newPassword) {
  return adminRequest('changePassword', { token, currentPassword, newPassword });
}

export async function cmsList(tab) {
  return adminRequest('cmsList', { tab });
}

export async function cmsAdd(token, tab, item) {
  const data = await adminRequest('cmsAdd', { token, tab, item });
  if (data?.success) clearCmsCache(tab);
  return data;
}

export async function cmsUpdate(token, tab, id, updates) {
  const data = await adminRequest('cmsUpdate', { token, tab, id, updates });
  if (data?.success) clearCmsCache(tab);
  return data;
}

export async function cmsDelete(token, tab, id) {
  const data = await adminRequest('cmsDelete', { token, tab, id });
  if (data?.success) clearCmsCache(tab);
  return data;
}

export async function cmsReorder(token, tab, orderedIds) {
  const data = await adminRequest('cmsReorder', { token, tab, orderedIds });
  if (data?.success) clearCmsCache(tab);
  return data;
}

export async function trackWebsiteVisit() {
  const session = getAdminSession();
  return adminRequest('trackVisit', session?.token ? { token: session.token } : {});
}

export async function getVisitStats(token) {
  return adminRequest('getVisitStats', { token });
}

export async function submitServiceRequest(payload) {
  return adminRequest('submitRequest', payload);
}

export async function listServiceRequests(token) {
  return adminRequest('listRequests', { token });
}

export async function updateServiceRequestStatus(token, id, status) {
  return adminRequest('updateRequestStatus', { token, id, status });
}
