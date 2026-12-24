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
  {
    id: 'lecturer-search-system',
    name: 'Lecturer Search System',
    url: 'https://script.google.com/macros/s/AKfycbxMgFl0ii9HiRMeqYeB1B5xqvIh504GlOJAGhu3s0ZKeBNumCjo6b2P2Sl4YYlAFj06/exec',
    description: 'Search and browse lecturer records.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'online-application-system',
    name: 'Online Application System',
    url: 'https://script.google.com/macros/s/AKfycbzlpZxVgyN8g5xPGJGk52MKOxCUd8fNutByTLfdMwk2YBh7PlehSl2S5gf5hxB5NhMC/exec',
    description: 'Online application submission portal.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'online-application-management',
    name: 'Online Application Management',
    url: 'https://script.google.com/macros/s/AKfycbwJTI0AqRS12LgVVnZeO_4x0sSQ3J510e2A9ZYAwMNa1WAnk8M0DqIXYYl7irparM5RJA/exec',
    description: 'Manage submitted online applications.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'student-course-evaluation',
    name: 'Student Course Evaluation',
    url: 'https://script.google.com/macros/s/AKfycbzQkLjvjNtKr22oqhP8FC1thIK8Y6NCuSQUSYmC4Ht7XPkjdWt9-CZVlL0wyrNKxqOG/exec',
    description: 'Student course evaluation form.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'analysis-student-course-evaluation',
    name: 'Analysis of Student Course Evaluation',
    url: 'https://script.google.com/macros/s/AKfycbyC3BXMS-ktHkRrV9pw6fY1TfVq5Ohn2Qaf7rDtBJuRYMpKkgNKRj0QROPXWWlLEMo4hQ/exec',
    description: 'Analytics dashboard for student course evaluations.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'event-attendance-form',
    name: 'Event Attendance Form',
    url: 'https://script.google.com/macros/s/AKfycbydGxf0SNFZ8HuKJasRT_sT3yh-cXEImR0ZFQGc3CFZzbQiIIypNEha1PHb7loVIR0B/exec',
    description: 'Record event attendance.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'faculty-examination-officers-registration',
    name: "Faculty/Departmental Examination Officers' Registration",
    url: 'https://script.google.com/macros/s/AKfycbzPqoAJKDv6Teo4hg8_eTV6fcqoTFsQYjVbGnWwjKMA1OAGg7iUYPg4LStLr4zmeUUeLw/exec',
    description: 'Register faculty and departmental examination officers.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'faculty-examination-officer-finder',
    name: 'Faculty/Departmental Examination Officer Finder',
    url: 'https://script.google.com/macros/s/AKfycbwXQTDgstqf2G5IpW42qb6JVOHEMhdFZ2XLc_ZztRtkEvNT1o0pa_DjuaYCv_e7mjD5/exec',
    description: 'Find faculty and departmental examination officers.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'university-course-search',
    name: 'University Course Search',
    url: 'https://script.google.com/macros/s/AKfycbyWApknb0ElD6chbNQTqcsHSJCu8dUbvt5R7Vdu0RBFjppJI3i0P2etJftA1IND-dEm/exec',
    description: 'Search university courses.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'departmental-registration-ug',
    name: 'Departmental Registration (UG)',
    url: 'https://script.google.com/macros/s/AKfycbzTBiWN3IwK4gh0t8obTn1TB8B9an6E_TG9zM6ACOOBQQvDQ4FA2G1cI-EqzgD-idKC/exec',
    description: 'Undergraduate departmental registration.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: "students-record-viewer",
    name: "Students' Record Viewer",
    url: 'https://script.google.com/macros/s/AKfycbxoMMRsiKPtMb-j11Hix-rGXRAcjKXFrf6c1cA_cPiE-B2Spa2s_0z_U48ufipb7k4c/exec',
    description: 'View student records.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'pre-workshop-assessment-lms',
    name: 'Pre-Workshop Assessment (LMS)',
    url: 'https://script.google.com/macros/s/AKfycbwhacsOtW7nu1M9HZ0sthQfjRlmSvgR6ZwfVrPAUmKuknhixnkSMpHYWocNQWEpExix/exec',
    description: 'Pre-workshop assessment for LMS.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'post-workshop-assessment',
    name: 'Post-Workshop Assessment',
    url: 'https://script.google.com/macros/s/AKfycbyCU7N9Pqd5NvMDopiQeTBApWzUoV11fxm7N0w83LLXXy1HDMezgDyLkXu9u3Oip5zR/exec',
    description: 'Post-workshop assessment.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'infrastructure-gap-identification',
    name: 'Infrastructure Gap Identification',
    url: 'https://script.google.com/macros/s/AKfycbxSV8V1xzL3lPm7oraZB3ueDMbv44vs0-k4PnDRuoR1k7Gftm8ZG4CX7xD60-gHYzw74g/exec',
    description: 'Identify infrastructure gaps.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'infrastructure-assessment-inventory',
    name: 'Infrastructure Assessment & Inventory System',
    url: 'https://script.google.com/macros/s/AKfycbxCELci2pykFFU-PUIcjWgDMZxtdeHMvW99Kzjv5XoXJRjTzsPobYXSAo6OYktbVJPu/exec',
    description: 'Infrastructure assessment and inventory.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'academic-activities-submission-portal',
    name: 'Academic Activities Submission Portal',
    url: 'https://script.google.com/macros/s/AKfycbzj4mqahwvGv2wxz5zy34xmHfPUSf_rAEmkdg9LzjvKQlWpO2_QJoTYs6d93FhgYujW/exec',
    description: 'Submit academic activities.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'tetfund-research-data-collection-form-v1',
    name: 'TETFund Research Data Collection Form',
    url: 'https://script.google.com/macros/s/AKfycbzWVU2PJB9Sx7PWlvVo7UmhXR3WioZDFlSfbbDPRmbjikJBNdJBnhd8jqeY0WQ329SM9g/exec',
    description: 'TETFund research data collection form.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'tetfund-research-data-collection-form-v2',
    name: 'TETFund Research Data Collection Form (v2)',
    url: 'https://script.google.com/macros/s/AKfycbxx5lBzMdx0juIfpAzwB_VPQAD-heqOKNirco5PuB9yntgEmBCgYd_aqI7iVeo_NBYQ/exec',
    description: 'TETFund research data collection form (second instance).',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'crmd-analytics-dashboard',
    name: 'CRMD Analytics Dashboard',
    url: 'https://script.google.com/macros/s/AKfycbw42l7CuYkx1EqY1dnDCNHLDOc_9mYN1-zcLW_kGy5zl4qDod4cn0k5fy1furWCyO0/exec',
    description: 'CRMD analytics dashboard.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'cisco-networking-academic-capacity-building',
    name: 'Cisco Networking Academic Capacity-Building Initiative',
    url: 'https://script.google.com/macros/s/AKfycbyGLvKeXHgpKWyYVv8Hi9yqeK6T42T7JFsmb0hxphq61k2dniMSjA4btUcMKWk4w8F70A/exec',
    description: 'Cisco Networking academic capacity-building initiative.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'ml-ai-driven',
    name: 'ML/AI-Driven',
    url: 'https://script.google.com/macros/s/AKfycbxdpw8aG-My9Z46FuUwMN4ZAEK9TLx7PQ0xH7Cx4N9pDAul_BSokh4lFYXL1yQWQM4lRA/exec',
    description: 'ML/AI-driven application.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'balm-in-gilead-foundation',
    name: 'Balm in Gilead Educational and Health Foundation',
    url: 'https://script.google.com/macros/s/AKfycbyXn4kT6gYuqswQ8UBr_g9Z0lmgBShamGCPfU6iOjUvi3QBEUkpZgbgD93vNUc86Uc/exec',
    description: 'Balm in Gilead Educational and Health Foundation.',
    roles: ['admin', 'coordinator'],
  },
  {
    id: 'nigerian-surgical-congress',
    name: 'Nigerian Surgical Congress',
    url: 'https://script.google.com/macros/s/AKfycbwsukiRNj4U8mz3vk9UcIVrMXAAppBljxClfxBAKKeSfulYOLLc7XCiZ7fpMtplKiKfQg/exec',
    description: 'Nigerian Surgical Congress.',
    roles: ['admin', 'coordinator'],
  },
];

export function adminEmbedUrl(url) {
  const separator = url.includes('?') ? '&' : '?';
  return `${url}${separator}embed=true`;
}
