export const ADMIN_USERNAME = 'abel.admin';

export const ADMIN_PASSWORD_SALT = '0950947a8adc7cc40829503a8d140594';

export const ADMIN_PASSWORD_HASH = '2b6d61a18625409cb230c2ee7249c52d12ad34c258cf26b4bf43310121cd456f';

export const ADMIN_SESSION_KEY = 'osagie_admin_session';

export const ADMIN_SESSION_DURATION = 12 * 60 * 60 * 1000;

export const ADMIN_APPS = [
  {
    id: 'course-participation-ug-analysis',
    name: 'Analysis of Course Participation (UG)',
    folder: '12_Analysis_of_Course_Participation_UG',
    url: 'https://script.google.com/macros/s/AKfycbz6GBzLOfUwmGw0JUNq4uUwv1TBopUKrYhBDrZydOKPhtbAWI3Y--vZ_9sQjoGwpEvbdg/exec',
    description: 'Analytics dashboard for undergraduate course participation data.',
  },
];

export function adminEmbedUrl(url) {
  const separator = url.includes('?') ? '&' : '?';
  return `${url}${separator}embed=true`;
}
