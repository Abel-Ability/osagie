// Writes one CSV per Sheet tab into ./cms_tabs.
// Headers match CMS_HEADERS in admin-auth/Code.gs exactly.
// Data comes from the site defaults, so nothing is lost when the tabs are rebuilt.
//
// Run: node scripts/export-cms-tabs.mjs

import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const root = resolve(import.meta.dirname, '..');
const outDir = resolve(root, 'cms_tabs');

const { publications, galleryImages, courseCodes, softwareTools, tutorialVideos, services, trainingProgrammes } =
  await import(pathToFileURL(resolve(root, 'src/lib/publications-data.js')).href);
const { ADDITIONAL_QUALIFICATIONS } = await import(pathToFileURL(resolve(root, 'src/lib/about-data.js')).href);
const { DEFAULT_QUALIFICATIONS, DEFAULT_INTERESTS, DEFAULT_ASSOCIATIONS } =
  await import(pathToFileURL(resolve(root, 'src/lib/site-content-defaults.js')).href);

// admin-config.js reads import.meta.env, so load it with a small shim.
const adminConfigSrc = readFileSync(resolve(root, 'src/lib/admin-config.js'), 'utf8')
  .replaceAll('import.meta.env', '({ VITE_ADMIN_API_URL: undefined })');
const { ADMIN_APPS } = await import(
  'data:text/javascript;charset=utf-8,' + encodeURIComponent(adminConfigSrc)
);

const HEADERS = {
  Announcements: ['Id', 'Date', 'Title', 'Content', 'Category', 'Notes', 'Active'],
  Course_Participation: ['Id', 'Title', 'Content', 'Image', 'Notes', 'URL', 'Featured', 'Active'],
  Software: ['Id', 'Title', 'Content', 'Image', 'Notes', 'URL', 'Featured', 'Active'],
  Courses: ['Id', 'Code', 'Title', 'URL', 'Active'],
  Tutorial_Videos: ['Id', 'Title', 'URL', 'Active'],
  Publications: ['Id', 'Year', 'Authors', 'Title', 'Journal', 'Category', 'Abstract', 'URL', 'DOI', 'Featured', 'Active'],
  Gallery: ['Id', 'Title', 'Content', 'Category', 'Notes', 'URL', 'Featured', 'Active'],
  Training: ['Id', 'Title', 'Content', 'Notes', 'Active'],
  Admin_Apps: ['Id', 'Title', 'Content', 'Notes', 'URL', 'Active'],
  Site_Content: ['Id', 'Page', 'Section', 'Label', 'Value', 'Active', 'Order'],
  About_Qualifications: ['Id', 'Degree', 'Field', 'Institution', 'Year', 'Active'],
  About_Interests: ['Id', 'Title', 'Description', 'Active'],
  About_Associations: ['Id', 'Title', 'Active'],
  Services: ['Id', 'Icon', 'Title', 'Content', 'Notes', 'Active'],
  admin: ['Username', 'Salt', 'Hash', 'Role', 'Active', 'SessionVersion', 'CreatedAt', 'LastLogin', 'Notes'],
  Site_Visits: ['Date', 'Visits'],
  Service_Requests: ['Id', 'Date', 'Type', 'Name', 'Email', 'Phone', 'Service', 'Details', 'Status'],
};

const rows = {
  Announcements: [],
  Course_Participation: softwareTools.map((tool, i) => ({
    Id: i + 1,
    Title: tool.name,
    Content: tool.description,
    Image: tool.videoUrl || '',
    Notes: (tool.features || []).join('; '),
    URL: tool.url || '',
    Featured: 'no',
    Active: 'yes',
  })),
  Software: [],
  Courses: courseCodes.map((course, i) => ({
    Id: i + 1,
    Code: course.code,
    Title: course.title,
    URL: course.url || '',
    Active: 'yes',
  })),
  Tutorial_Videos: tutorialVideos.map((video, i) => ({
    Id: i + 1,
    Title: video.title,
    URL: video.url,
    Active: 'yes',
  })),
  Publications: publications.map(pub => ({
    Id: pub.id,
    Year: pub.year,
    Authors: pub.authors,
    Title: pub.title,
    Journal: pub.journal,
    Category: pub.tag,
    Abstract: pub.abstract || '',
    URL: pub.download || '',
    DOI: pub.doi || '',
    Featured: 'no',
    Active: 'yes',
  })),
  Gallery: galleryImages.map(img => ({
    Id: img.id,
    Title: img.title,
    Content: '',
    Category: img.category,
    Notes: img.subcategory || '',
    URL: img.src,
    Featured: 'no',
    Active: 'yes',
  })),
  Training: trainingProgrammes.map((prog, i) => ({
    Id: i + 1,
    Title: prog.title,
    Content: prog.description,
    Notes: prog.duration,
    Active: 'yes',
  })),
  Admin_Apps: ADMIN_APPS.map((app, i) => ({
    Id: i + 1,
    Title: app.name,
    Content: app.description,
    Notes: (app.roles || []).join('; '),
    URL: app.url,
    Active: 'yes',
  })),
  Site_Content: [],
  About_Qualifications: [...DEFAULT_QUALIFICATIONS, ...ADDITIONAL_QUALIFICATIONS].map((q, i) => ({
    Id: i + 1,
    Degree: q.degree,
    Field: q.field,
    Institution: q.institution,
    Year: q.year,
    Active: 'yes',
  })),
  About_Interests: DEFAULT_INTERESTS.map((interest, i) => ({
    Id: i + 1,
    Title: interest.name,
    Description: interest.description,
    Active: 'yes',
  })),
  About_Associations: DEFAULT_ASSOCIATIONS.map((assoc, i) => ({
    Id: i + 1,
    Title: assoc.name,
    Active: 'yes',
  })),
  Services: services.map(service => ({
    Id: service.id,
    Icon: service.icon,
    Title: service.title,
    Content: service.description,
    Notes: (service.subservices || []).join('; '),
    Active: 'yes',
  })),
  admin: [],
  Site_Visits: [],
  Service_Requests: [],
};

function cell(value) {
  const text = value === undefined || value === null ? '' : String(value);
  return /[",\n\r]/.test(text) ? '"' + text.replaceAll('"', '""') + '"' : text;
}

mkdirSync(outDir, { recursive: true });
for (const [tab, headers] of Object.entries(HEADERS)) {
  const lines = [headers.map(cell).join(',')];
  for (const row of rows[tab]) {
    lines.push(headers.map(h => cell(row[h])).join(','));
  }
  writeFileSync(resolve(outDir, `${tab}.csv`), lines.join('\r\n') + '\r\n', 'utf8');
  console.log(`${tab}.csv  ${rows[tab].length} rows`);
}
