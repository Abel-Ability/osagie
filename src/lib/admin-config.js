export const ADMIN_API_URL =
  import.meta.env.VITE_ADMIN_API_URL ||
  'https://script.google.com/macros/s/AKfycbw4b0uxv2Ok5FQ6GbSiMNX2kkDWpS_qwSYrVOeA4wcnHOs-HzemOHDKaFgOFdRZYz9Geg/exec';

export const ADMIN_SESSION_KEY = 'osagie_admin_session';

export const ADMIN_SESSION_DURATION = 6 * 60 * 60 * 1000;

export const ADMIN_APPS = [
  {
    id: 'course-participation-ug-analysis',
    name: 'Analysis of Course Participation (UG)',
    url: 'https://script.google.com/macros/s/AKfycbz6GBzLOfUwmGw0JUNq4uUwv1TBopUKrYhBDrZydOKPhtbAWI3Y--vZ_9sQjoGwpEvbdg/exec',
    description: 'Analytics dashboard for undergraduate course participation data.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'course-participation-pg-analysis',
    name: 'Analysis of Course Participation (PG)',
    url: 'https://script.google.com/macros/s/AKfycbykHq0_qIVYJfLsP6dypUmN3s7uG8om8QJaLmtOcvyvIzbBksPYdkbmN_Gf38gP-UWP/exec',
    description: 'Analytics dashboard for postgraduate course participation data.',
    roles: ['admin', 'coordinator'],
  },
];

export function adminEmbedUrl(url) {
  const separator = url.includes('?') ? '&' : '?';
  return `${url}${separator}embed=true`;
}
