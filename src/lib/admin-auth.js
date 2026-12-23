import {
  ADMIN_USERNAME,
  ADMIN_PASSWORD_SALT,
  ADMIN_PASSWORD_HASH,
  ADMIN_SESSION_KEY,
  ADMIN_SESSION_DURATION,
} from './admin-config';

async function digest(text) {
  const data = new TextEncoder().encode(text);
  const buffer = await crypto.subtle.digest('SHA-256', data);
  return Array.from(new Uint8Array(buffer))
    .map(byte => byte.toString(16).padStart(2, '0'))
    .join('');
}

export async function verifyAdmin(username, password) {
  const cleanUser = (username || '').trim();
  if (cleanUser !== ADMIN_USERNAME || !password) return false;
  const hash = await digest(`${ADMIN_PASSWORD_SALT}:${cleanUser}:${password}`);
  return hash === ADMIN_PASSWORD_HASH;
}

export function createAdminSession() {
  const bytes = new Uint8Array(24);
  crypto.getRandomValues(bytes);
  const token = Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('');
  const session = { token, expiresAt: Date.now() + ADMIN_SESSION_DURATION };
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
