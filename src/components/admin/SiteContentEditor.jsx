import React, { useState, useEffect, useCallback } from 'react';
import { Layout, RefreshCw, Save, Upload } from 'lucide-react';
import { cmsList, cmsAdd, cmsUpdate } from '@/lib/admin-auth';
import { uploadFile } from '@/lib/file-upload';
import { PAGE_SECTIONS, PAGE_SECTION_LABELS } from '@/lib/page-sections';
import { clearCmsCache } from '@/lib/cms-client';
import { useToast } from '@/components/ui/use-toast';
import {
  DEFAULT_IDENTITY,
  DEFAULT_NAV,
  DEFAULT_HERO_BUTTONS,
  DEFAULT_ABOUT_LABELS,
  DEFAULT_HERO,
  DEFAULT_ABOUT,
  DEFAULT_SERVICES_TEXT,
  DEFAULT_HOME_TOOLS,
  DEFAULT_HOME_FEATURED_PUBLICATIONS,
  DEFAULT_HOME_FEATURED_GALLERY,
  DEFAULT_TRAINING_SECTION,
  DEFAULT_CONTACT,
  DEFAULT_FOOTER,
  DEFAULT_SERVICES_OVERVIEW,
  DEFAULT_SOFTWARE_PAGE,
  DEFAULT_STUDENT_TOOLS,
  DEFAULT_GALLERY_PAGE,
  DEFAULT_PUBLICATIONS_PAGE,
  DEFAULT_TERMS,
  DEFAULT_STATS_TEXT,
  DEFAULT_SERVICE_OPTIONS,
  DEFAULT_FREE_QTI_TEXT,
} from '@/lib/site-content-defaults';
import {
  ABOUT_INTRO_PARAGRAPHS,
  ADDITIONAL_QUALIFICATIONS,
  WORKING_EXPERIENCE,
  ADMINISTRATIVE_RESPONSIBILITIES,
  POSTGRADUATE_SUPERVISION,
  INTERNAL_EXAMINATION,
  COURSES_UNDERGRADUATE,
  COURSES_POSTGRADUATE,
  CONFERENCES,
  WORKSHOPS,
  APPOINTMENTS,
} from '@/lib/about-data';
import { SCHOLAR_FALLBACK as SCHOLAR_DEFAULTS } from '@/lib/scholar-client';

const FIELD_SEP = '|';

const heroField = (label, title, type = 'text', hint) => ({
  label, title, type, hint,
  default: DEFAULT_HERO[label],
});

const aboutField = (label, title, type = 'text', hint) => ({
  label, title, type, hint,
  default: DEFAULT_ABOUT[label],
});

const simpleField = (defaults, label, title, type = 'text', hint) => ({
  label, title, type, hint,
  default: defaults[label],
});

const listField = (label, title, hint) => ({
  label, title, type: 'list', hint,
  default: '',
});

const serializeQualifications = (list) => list.map(q => `${q.degree}|${q.field}|${q.institution}|${q.year}`).join('\n');
const serializeCareer = (list) => list.map(e => `${e.period}|${e.role}|${e.place}`).join('\n');
const serializeGroups = (groups) => groups.flatMap(g => g.items.map(i => `${g.session}|${i.title}|${i.by}`)).join('\n');
const serializeCourses = (list) => list.join('\n');
const serializeBookChapter = (ch) => `${ch.year}|${ch.title}|${ch.authors}|${ch.book}|${ch.pages}|${ch.publisher}`;
const serializeAppointments = (groups) => groups.flatMap(g => g.committees.map(c => `${g.year}|${c}`)).join('\n');

const ABOUT_BIO_DEFAULTS = {
  storyParagraph1: ABOUT_INTRO_PARAGRAPHS[0],
  storyParagraph2: ABOUT_INTRO_PARAGRAPHS[1],
  storyParagraph3: ABOUT_INTRO_PARAGRAPHS[2],
};

const ABOUT_DEFAULTS = {
  additionalQualifications: serializeQualifications(ADDITIONAL_QUALIFICATIONS),
  workingExperience: serializeCareer(WORKING_EXPERIENCE),
  adminResponsibilities: serializeCareer(ADMINISTRATIVE_RESPONSIBILITIES),
  postgraduateSupervision: serializeGroups(POSTGRADUATE_SUPERVISION.map(g => ({ session: g.session, items: g.theses }))),
  internalExamination: serializeGroups(INTERNAL_EXAMINATION.map(g => ({ session: g.session, items: g.theses }))),
  undergraduateCourses: serializeCourses(COURSES_UNDERGRADUATE),
  postgraduateCourses: serializeCourses(COURSES_POSTGRADUATE),
  bookChapter: serializeBookChapter([]),
  conferences: serializeCourses(CONFERENCES),
  workshops: serializeCourses(WORKSHOPS),
  appointments: serializeAppointments(APPOINTMENTS),
};

const GROUPS = [
  {
    title: 'Site — Name, Title and Photo',
    page: 'site',
    section: 'identity',
    fields: [
      simpleField(DEFAULT_IDENTITY, 'fullName', 'Full name', 'text', 'Shown on the About and Publications pages.'),
      simpleField(DEFAULT_IDENTITY, 'roleLine', 'Job title', 'text', 'For example: Professor of Applied Geophysics.'),
      simpleField(DEFAULT_IDENTITY, 'department', 'Department and institution'),
      simpleField(DEFAULT_IDENTITY, 'photoUrl', 'Profile photo link', 'image', 'Paste a public image link that starts with https://. Leave empty to keep the photo in the code.'),
      simpleField(DEFAULT_IDENTITY, 'photoAlt', 'Photo description (alt text)'),
      simpleField(DEFAULT_IDENTITY, 'quote', 'Short quote'),
    ],
    note: 'The name uses the Home — Hero name when you set one there.',
  },
  {
    title: 'Site — Menu Labels',
    page: 'site',
    section: 'nav',
    fields: [
      simpleField(DEFAULT_NAV, 'home', 'Home'),
      simpleField(DEFAULT_NAV, 'about', 'About'),
      simpleField(DEFAULT_NAV, 'publications', 'Publications'),
      simpleField(DEFAULT_NAV, 'gallery', 'Gallery'),
      simpleField(DEFAULT_NAV, 'software', 'Software'),
      simpleField(DEFAULT_NAV, 'studentTools', 'Student Tools'),
      simpleField(DEFAULT_NAV, 'services', 'Services'),
      simpleField(DEFAULT_NAV, 'contact', 'Contact button'),
    ],
    note: 'These labels show in the top bar and the mobile menu.',
  },
  {
    title: 'Home — Hero',
    page: 'home',
    section: 'hero',
    fields: [
      heroField('siteName', 'Name'),
      heroField('titles', 'Roles (typewriter titles)', 'text', 'Separate each role with a semicolon ( ; ).'),
      heroField('institution', 'Institution'),
      heroField('openingMessage', 'Opening message', 'textarea'),
    ],
  },
  {
    title: 'Home — Hero Buttons',
    page: 'home',
    section: 'hero-buttons',
    fields: [
      simpleField(DEFAULT_HERO_BUTTONS, 'publications', 'Publications button'),
      simpleField(DEFAULT_HERO_BUTTONS, 'gallery', 'Gallery button'),
      simpleField(DEFAULT_HERO_BUTTONS, 'services', 'Services button'),
      simpleField(DEFAULT_HERO_BUTTONS, 'contact', 'Contact button'),
    ],
  },
  {
    title: 'Home — Stats Bar',
    page: 'home',
    section: 'stats',
    fields: [
      simpleField({ items: DEFAULT_STATS_TEXT }, 'items', 'Stat cards', 'list', 'One card per line: Value | Suffix | Label. Add a line to add a card, remove a line to delete it.'),
    ],
  },
  {
    title: 'Home — Student Tools',
    page: 'home',
    section: 'tools',
    fields: [
      simpleField(DEFAULT_HOME_TOOLS, 'heading', 'Section heading'),
      simpleField(DEFAULT_HOME_TOOLS, 'subtitle', 'Section description', 'textarea'),
    ],
    note: 'The tool cards shown here come from the Course_Participation tab.',
  },
  {
    title: 'Home — Featured Publications',
    page: 'home',
    section: 'featured-publications',
    fields: [
      simpleField(DEFAULT_HOME_FEATURED_PUBLICATIONS, 'eyebrow', 'Eyebrow label'),
      simpleField(DEFAULT_HOME_FEATURED_PUBLICATIONS, 'heading', 'Heading'),
    ],
    note: 'The featured papers come from the Publications tab.',
  },
  {
    title: 'Home — Featured Maps',
    page: 'home',
    section: 'featured-gallery',
    fields: [
      simpleField(DEFAULT_HOME_FEATURED_GALLERY, 'eyebrow', 'Eyebrow label'),
      simpleField(DEFAULT_HOME_FEATURED_GALLERY, 'heading', 'Heading'),
    ],
    note: 'The featured maps come from the Gallery tab.',
  },
  {
    title: 'Home — Services Overview',
    page: 'home',
    section: 'services-overview',
    fields: [
      simpleField(DEFAULT_SERVICES_OVERVIEW, 'heading', 'Section heading'),
      simpleField(DEFAULT_SERVICES_OVERVIEW, 'subtitle', 'Section description', 'textarea'),
    ],
    note: 'The service cards shown here are the top services; full cards are managed in the Services tab.',
  },
  {
    title: 'About Page',
    page: 'about',
    section: '',
    fields: [
      aboutField('biographyParagraph1', 'Biography — paragraph 1', 'textarea', 'Basic HTML tags such as <em>…</em> are allowed.'),
      aboutField('teachingYears', 'Teaching years'),
      aboutField('teachingDescription', 'Teaching description', 'textarea'),
    ],
    note: 'Qualifications, research interests and associations are edited in their own tabs.',
  },
  {
    title: 'Services Page',
    page: 'services',
    section: '',
    fields: [
      simpleField(DEFAULT_SERVICES_TEXT, 'servicesHeading', 'Services page heading'),
      simpleField(DEFAULT_SERVICES_TEXT, 'servicesSubtitle', 'Services page subtitle', 'textarea'),
      simpleField(DEFAULT_SERVICES_TEXT, 'qtiTitle', 'Free QTI tool title'),
      simpleField(DEFAULT_SERVICES_TEXT, 'qtiDescription', 'Free QTI tool description', 'textarea'),
      simpleField(DEFAULT_SERVICES_TEXT, 'ctaHeading', 'Bottom call-to-action heading'),
      simpleField(DEFAULT_SERVICES_TEXT, 'ctaSubtitle', 'Bottom call-to-action text', 'textarea'),
    ],
    note: 'The service cards are edited in the Services tab.',
  },
  {
    title: 'Services — Training Programmes',
    page: 'services',
    section: 'training',
    fields: [
      simpleField(DEFAULT_TRAINING_SECTION, 'heading', 'Section heading'),
      simpleField(DEFAULT_TRAINING_SECTION, 'subtitle', 'Section subtitle', 'textarea'),
    ],
    note: 'Training programme entries are managed in the Training tab.',
  },
  {
    title: 'Contact Page — Service List',
    page: 'contact',
    section: 'services',
    fields: [
      simpleField(DEFAULT_SERVICE_OPTIONS, 'services', 'Service list', 'list', 'One service per line. The Contact form uses this list.'),
    ],
    note: 'Add or remove a line to add or remove a choice in the Contact form dropdown.',
  },
  {
    title: 'Services — Free Tool Points',
    page: 'services',
    section: 'free-qti',
    fields: [
      simpleField(DEFAULT_FREE_QTI_TEXT, 'points', 'Free tool — bullet points', 'list', 'One point per line.'),
    ],
  },
  {
    title: 'Contact Page',
    page: 'contact',
    section: '',
    fields: [
      simpleField(DEFAULT_CONTACT, 'heading', 'Page heading'),
      simpleField(DEFAULT_CONTACT, 'subtitle', 'Page subtitle', 'textarea'),
      simpleField(DEFAULT_CONTACT, 'email', 'Email address'),
      simpleField(DEFAULT_CONTACT, 'whatsapp', 'WhatsApp number', 'text', 'Digits are used for the WhatsApp link.'),
      simpleField(DEFAULT_CONTACT, 'institution', 'Institution'),
      simpleField(DEFAULT_CONTACT, 'successMessage', 'Message after sending', 'textarea'),
    ],
  },
  {
    title: 'Publications — Google Scholar',
    page: 'publications',
    section: 'scholar',
    fields: [
      simpleField(SCHOLAR_DEFAULTS, 'citations', 'Total citations'),
      simpleField(SCHOLAR_DEFAULTS, 'hIndex', 'h-index'),
      simpleField(SCHOLAR_DEFAULTS, 'byYear', 'Citations per year', 'textarea', 'Semicolon-separated Year:Count pairs, e.g. 2024:14; 2025:27; 2026:30'),
    ],
    note: 'Update these when your Google Scholar metrics change. The Publications page bar chart and headline numbers read from here.',
  },
  {
    title: 'About Me — Narrative',
    page: 'about',
    section: 'bio',
    fields: [
      simpleField(ABOUT_BIO_DEFAULTS, 'storyParagraph1', 'Biography paragraph 1', 'textarea'),
      simpleField(ABOUT_BIO_DEFAULTS, 'storyParagraph2', 'Biography paragraph 2', 'textarea'),
      simpleField(ABOUT_BIO_DEFAULTS, 'storyParagraph3', 'Biography paragraph 3', 'textarea'),
    ],
    note: 'CV-based narrative shown at the top of the About page. Leave blank to use the document defaults.',
  },
  {
    title: 'About — Section Headings',
    page: 'about',
    section: 'labels',
    fields: [
      simpleField(DEFAULT_ABOUT_LABELS, 'headline', 'Intro headline (typewriter)', 'text', 'The large line at the top of the About page.'),
      simpleField(DEFAULT_ABOUT_LABELS, 'readWork', 'Intro button 1'),
      simpleField(DEFAULT_ABOUT_LABELS, 'getInTouch', 'Intro button 2'),
      simpleField(DEFAULT_ABOUT_LABELS, 'educationTitle', 'Education — heading'),
      simpleField(DEFAULT_ABOUT_LABELS, 'educationLead', 'Education — lead text', 'textarea'),
      simpleField(DEFAULT_ABOUT_LABELS, 'careerTitle', 'Career — heading'),
      simpleField(DEFAULT_ABOUT_LABELS, 'careerLead', 'Career — lead text', 'textarea'),
      simpleField(DEFAULT_ABOUT_LABELS, 'academicRank', 'Career — first label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'adminResponsibilities', 'Career — second label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'supervisionTitle', 'Supervision — heading'),
      simpleField(DEFAULT_ABOUT_LABELS, 'supervisionLead', 'Supervision — lead text', 'textarea'),
      simpleField(DEFAULT_ABOUT_LABELS, 'postgraduateSupervision', 'Supervision — first label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'internalExamination', 'Supervision — second label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'teachingTitle', 'Teaching — heading'),
      simpleField(DEFAULT_ABOUT_LABELS, 'teachingLead', 'Teaching — lead text', 'textarea'),
      simpleField(DEFAULT_ABOUT_LABELS, 'undergraduateCourses', 'Teaching — undergraduate label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'postgraduateCourses', 'Teaching — postgraduate label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'associations', 'Teaching — associations label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'researchInterests', 'Teaching — interests label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'selectInterest', 'Interests — empty hint'),
      simpleField(DEFAULT_ABOUT_LABELS, 'serviceTitle', 'Service — heading'),
      simpleField(DEFAULT_ABOUT_LABELS, 'serviceLead', 'Service — lead text', 'textarea'),
      simpleField(DEFAULT_ABOUT_LABELS, 'conferences', 'Service — conferences label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'workshops', 'Service — workshops label'),
      simpleField(DEFAULT_ABOUT_LABELS, 'appointments', 'Service — appointments label'),
    ],
    note: 'The lists under each heading are edited in the About Me groups below, or in their own tabs.',
  },
  {
    title: 'About Me — Additional Qualifications',
    page: 'about',
    section: 'qualifications',
    fields: [
      listField('additionalQualifications', 'Additional qualifications', 'One per line: Degree | Field | Institution | Year. These append to the Qualifications tab entries.'),
    ],
  },
  {
    title: 'About Me — Career',
    page: 'about',
    section: 'career',
    fields: [
      listField('workingExperience', 'Academic career', 'One per line: Period | Role | Place.'),
    ],
  },
  {
    title: 'About Me — Administration',
    page: 'about',
    section: 'administration',
    fields: [
      listField('adminResponsibilities', 'Administrative responsibilities', 'One per line: Period | Role | Place.'),
    ],
  },
  {
    title: 'About Me — Supervision & Examination',
    page: 'about',
    section: 'supervision-examination',
    fields: [
      listField('postgraduateSupervision', 'Postgraduate supervision', 'One per line: Session | Thesis title | by Name.'),
      listField('internalExamination', 'Internal examination', 'One per line: Session | Thesis title | by Name.'),
    ],
  },
  {
    title: 'About Me — Teaching',
    page: 'about',
    section: 'teaching',
    fields: [
      listField('undergraduateCourses', 'Undergraduate courses', 'One course per line.'),
      listField('postgraduateCourses', 'Postgraduate courses', 'One course per line.'),
    ],
  },
  {
    title: 'About Me — Service',
    page: 'about',
    section: 'service',
    fields: [
      listField('bookChapter', 'Book chapters', 'One per line: Year | Title | Authors | In Book (pp.), Publisher'),
      listField('conferences', 'Conferences', 'One conference per line.'),
      listField('workshops', 'Workshops', 'One workshop per line.'),
      listField('appointments', 'Committee appointments', 'One per line: Year | Committee.'),
    ],
    note: 'Each line is one book chapter in format: Year | Title | Authors | In Book pp. Publisher'
  },
  {
    title: 'Software Page',
    page: 'software',
    section: '',
    fields: [
      simpleField(DEFAULT_SOFTWARE_PAGE, 'heading', 'Page heading'),
      simpleField(DEFAULT_SOFTWARE_PAGE, 'subtitle', 'Page subtitle', 'textarea'),
    ],
    note: 'The app cards shown on this page come from the Software tab.',
  },
  {
    title: 'Student Tools Page',
    page: 'student-tools',
    section: '',
    fields: [
      simpleField(DEFAULT_STUDENT_TOOLS, 'heading', 'Page heading'),
      simpleField(DEFAULT_STUDENT_TOOLS, 'subtitle', 'Page subtitle', 'textarea'),
    ],
    note: 'Content comes from the Course_Participation, Courses and Tutorial_Videos tabs.',
  },
  {
    title: 'Gallery Page',
    page: 'gallery',
    section: '',
    fields: [
      simpleField(DEFAULT_GALLERY_PAGE, 'heading', 'Page heading'),
      simpleField(DEFAULT_GALLERY_PAGE, 'subtitle', 'Page subtitle', 'textarea'),
    ],
    note: 'Gallery items are managed in the Gallery tab.',
  },
  {
    title: 'Publications Page',
    page: 'publications',
    section: 'header',
    fields: [
      simpleField(DEFAULT_PUBLICATIONS_PAGE, 'heading', 'Page heading'),
      simpleField(DEFAULT_PUBLICATIONS_PAGE, 'subtitle', 'Page subtitle', 'textarea'),
    ],
    note: 'Publication entries are managed in the Publications tab.',
  },
  {
    title: 'Terms of Service Page',
    page: 'terms',
    section: '',
    fields: [
      simpleField(DEFAULT_TERMS, 'heading', 'Page heading'),
      simpleField(DEFAULT_TERMS, 'subtitle', 'Page subtitle'),
      simpleField(DEFAULT_TERMS, 'copyright', 'Copyright notice', 'textarea', 'Basic HTML tags are allowed.'),
      simpleField(DEFAULT_TERMS, 'intellectualProperty', 'Intellectual property', 'textarea', 'Basic HTML tags such as <p> and <ul> are allowed.'),
      simpleField(DEFAULT_TERMS, 'prohibitedActivities', 'Prohibited activities', 'textarea', 'Basic HTML tags such as <p> and <ul> are allowed.'),
      simpleField(DEFAULT_TERMS, 'authorizedUse', 'Authorized use', 'textarea'),
      simpleField(DEFAULT_TERMS, 'enforcement', 'Enforcement', 'textarea'),
      simpleField(DEFAULT_TERMS, 'permissionContact', 'Permission contact', 'textarea'),
      simpleField(DEFAULT_TERMS, 'lastUpdated', 'Last updated line'),
    ],
  },
  {
    title: 'Footer',
    page: 'footer',
    section: '',
    fields: [
      simpleField(DEFAULT_FOOTER, 'copyright', 'Copyright line'),
      simpleField(DEFAULT_FOOTER, 'disclaimer', 'Disclaimer', 'textarea'),
      simpleField(DEFAULT_FOOTER, 'creditName', 'Name credit'),
      simpleField(DEFAULT_FOOTER, 'socialLinks', 'Social links', 'textarea', 'One per line: Name | URL'),
    ],
  },
];

function fieldKey(group, label) {
  return `${group.page}${FIELD_SEP}${group.section}${FIELD_SEP}${label}`;
}

function rowKey(row) {
  return `${row.Page || ''}${FIELD_SEP}${row.Section || ''}${FIELD_SEP}${row.Label || ''}`;
}

function parseValue(def, raw, exists) {
  return exists ? String(raw ?? '') : def.default;
}

function serializeValue(def, value) {
  return String(value ?? '');
}

function sectionKey(page, id) {
  return `${page}${FIELD_SEP}${id}`;
}

function buildSectionValues(rows) {
  const values = {};
  const rowMap = new Map();
  (rows || []).forEach(row => {
    if (String(row.Page || '').toLowerCase() !== 'sections') return;
    rowMap.set(`${String(row.Section || '').toLowerCase()}|${String(row.Label || '').toLowerCase()}`, row);
  });
  Object.entries(PAGE_SECTIONS).forEach(([page, list]) => {
    list.forEach((section, index) => {
      const row = rowMap.get(`${page}|${section.id}`);
      const hidden = row ? /^(no|false|0|hidden)$/i.test(String(row.Value || '').trim()) : false;
      const order = row && Number(row.Order) > 0 ? Number(row.Order) : index + 1;
      values[sectionKey(page, section.id)] = { visible: !hidden, order };
    });
  });
  return values;
}

function buildValues(rows) {
  const rowMap = new Map((rows || []).map(row => [rowKey(row), row]));
  const values = {};
  GROUPS.forEach(group => {
    group.fields.forEach(({ label, type, default: defaultValue }) => {
      const def = { type, default: defaultValue };
      const k = fieldKey(group, label);
      const row = rowMap.get(k);
      values[k] = parseValue(def, row ? row.Value : undefined, Boolean(row));
    });
  });
  return values;
}

function StatusMessage({ status }) {
  if (!status) return null;
  return (
    <div
      role="alert"
      className={`rounded-md border px-3 py-2 text-sm ${
        status.type === 'error'
          ? 'border-destructive/40 bg-destructive/10 text-destructive'
          : 'border-primary/40 bg-primary/10 text-foreground'
      }`}
    >
      {status.message}
    </div>
  );
}

const inputClass =
  'w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-gold';

export default function SiteContentEditor({ token }) {
  const { toast } = useToast();
  const [rows, setRows] = useState([]);
  const [values, setValues] = useState(() => buildValues([]));
  const [sectionValues, setSectionValues] = useState(() => buildSectionValues([]));
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingKey, setUploadingKey] = useState('');
  const [status, setStatus] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setStatus(null);
    try {
      const data = await cmsList('Site_Content');
      if (data?.success) {
        const items = data.items || [];
        setRows(items);
        setValues(buildValues(items));
        setSectionValues(buildSectionValues(items));
      } else {
        setStatus({ type: 'error', message: data?.message || 'Could not load site content.' });
      }
    } catch (err) {
      setStatus({ type: 'error', message: err.message });
      toast({ title: 'Load failed', description: err.message, variant: 'destructive' });
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => { load(); }, [load]);

  const setValue = (key, next) => setValues(prev => ({ ...prev, [key]: next }));

  const setSectionValue = (key, patch) =>
    setSectionValues(prev => ({ ...prev, [key]: { ...prev[key], ...patch } }));

  const handlePhotoPick = async (event, key) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    setUploadingKey(key);
    try {
      const url = await uploadFile(file);
      setValue(key, url);
      setStatus({ type: 'success', message: 'Photo uploaded. Press Save Changes to keep it.' });
    } catch (err) {
      setStatus({ type: 'error', message: err.message || 'Photo upload failed.' });
    } finally {
      setUploadingKey('');
    }
  };

  const handleSave = async event => {
    event.preventDefault();
    setStatus(null);
    setSaving(true);
    const rowMap = new Map(rows.map(row => [rowKey(row), row]));
    const ops = [];
    GROUPS.forEach(group => {
      group.fields.forEach((field, index) => {
        const def = { type: field.type, default: field.default };
        const k = fieldKey(group, field.label);
        const serialized = serializeValue(def, values[k]);
        const existing = rowMap.get(k);
        if (existing) {
          if (serialized !== String(existing.Value ?? '')) {
            ops.push({ type: 'update', id: existing.Id, updates: { Value: serialized } });
          }
        } else if (serialized !== serializeValue(def, field.default)) {
          ops.push({
            type: 'add',
            page: group.page,
            section: group.section,
            label: field.label,
            value: serialized,
            order: index + 1,
          });
        }
      });
    });

    const sectionRowMap = new Map(
      rows
        .filter(row => String(row.Page || '').toLowerCase() === 'sections')
        .map(row => [`${String(row.Section || '').toLowerCase()}|${String(row.Label || '').toLowerCase()}`, row])
    );
    Object.entries(PAGE_SECTIONS).forEach(([page, list]) => {
      list.forEach((section, index) => {
        const value = sectionValues[sectionKey(page, section.id)];
        if (!value) return;
        const visibleText = value.visible ? 'yes' : 'no';
        const order = Number(value.order) > 0 ? Number(value.order) : index + 1;
        const existing = sectionRowMap.get(`${page}|${section.id}`);
        if (existing) {
          const updates = {};
          if (String(existing.Value ?? '') !== visibleText) updates.Value = visibleText;
          if (Number(existing.Order) !== order) updates.Order = order;
          if (Object.keys(updates).length > 0) ops.push({ type: 'update', id: existing.Id, updates });
        } else if (!value.visible || order !== index + 1) {
          ops.push({ type: 'add', page: 'sections', section: page, label: section.id, value: visibleText, order });
        }
      });
    });

    if (ops.length === 0) {
      setSaving(false);
      setStatus({ type: 'success', message: 'No changes to save.' });
      return;
    }

    let failed = null;
    try {
      for (const op of ops) {
        const res =
          op.type === 'update'
            ? await cmsUpdate(token, 'Site_Content', op.id, op.updates)
            : await cmsAdd(token, 'Site_Content', {
                Page: op.page,
                Section: op.section,
                Label: op.label,
                Value: op.value,
                Active: 'yes',
                Order: op.order,
              });
        if (!res?.success) {
          failed = res?.message || 'Could not save a field.';
          break;
        }
      }
    } catch (err) {
      failed = err.message;
    }

    clearCmsCache('Site_Content');
    if (failed) {
      setStatus({ type: 'error', message: failed });
      toast({ title: 'Save failed', description: failed, variant: 'destructive' });
    } else {
      setStatus({ type: 'success', message: 'Site content saved. Public pages update within about a minute.' });
      toast({ title: 'Saved', description: 'Site content saved.' });
    }
    setSaving(false);
    await load();
  };

  const renderField = (group, field) => {
    const k = fieldKey(group, field.label);
    const value = values[k];

    if (field.type === 'textarea' || field.type === 'list') {
      return (
        <div key={k} className="space-y-1.5">
          <label htmlFor={k} className="block text-sm font-medium">{field.title}</label>
          <textarea
            id={k}
            rows={field.type === 'list' ? 6 : (String(field.default || '').length > 180 ? 5 : 3)}
            value={value || ''}
            onChange={e => setValue(k, e.target.value)}
            className={`${inputClass} leading-relaxed font-mono`}
          />
          {field.hint && <p className="text-xs text-muted-foreground">{field.hint}</p>}
        </div>
      );
    }

    if (field.type === 'image') {
      return (
        <div key={k} className="space-y-1.5">
          <label htmlFor={k} className="block text-sm font-medium">{field.title}</label>
          <div className="flex items-center gap-3">
            {value ? (
              <img src={value} alt="" className="w-14 h-14 rounded-full object-cover border border-border shrink-0" />
            ) : null}
            <input
              id={k}
              type="text"
              value={value || ''}
              onChange={e => setValue(k, e.target.value)}
              placeholder="https://…"
              className={inputClass}
            />
          </div>
          <label className="inline-flex items-center gap-2 px-3 py-2 rounded-md border border-input text-sm cursor-pointer hover:bg-muted transition-colors">
            <Upload className="w-4 h-4 text-gold" />
            {uploadingKey === k ? 'Uploading…' : 'Upload photo'}
            <input
              type="file"
              accept="image/*"
              className="hidden"
              disabled={uploadingKey === k}
              onChange={e => handlePhotoPick(e, k)}
            />
          </label>
          {field.hint && <p className="text-xs text-muted-foreground">{field.hint}</p>}
        </div>
      );
    }

    return (
      <div key={k} className="space-y-1.5">
        <label htmlFor={k} className="block text-sm font-medium">{field.title}</label>
        <input
          id={k}
          type="text"
          value={value || ''}
          onChange={e => setValue(k, e.target.value)}
          className={inputClass}
        />
        {field.hint && <p className="text-xs text-muted-foreground">{field.hint}</p>}
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h2 className="font-heading text-2xl font-bold mb-1 flex items-center gap-2">
            <Layout className="w-5 h-5 text-gold" /> Site Content
          </h2>
          <p className="text-sm text-muted-foreground">
            Edit the name, job title, photo, menu labels, form lists and the text shown on every page. You can also show, hide and reorder the page sections. Empty fields show the page default.
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={loading || saving}
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors disabled:opacity-60 self-start"
        >
          <RefreshCw className="w-4 h-4" /> Reload
        </button>
      </div>

      <StatusMessage status={status} />

      {loading ? (
        <p className="p-6 text-sm text-muted-foreground bg-card border border-border rounded-xl">Loading site content…</p>
      ) : (
        <form onSubmit={handleSave} className="space-y-6">
          <div className="bg-card border border-border rounded-xl p-6 space-y-5">
            <div>
              <h3 className="font-heading text-lg font-semibold">Page Sections — show, hide and reorder</h3>
              <p className="text-xs text-muted-foreground mt-1">
                Clear a tick to hide a section on the live page. A lower number shows first. The section content stays in its own tab or group.
              </p>
            </div>
            {Object.entries(PAGE_SECTIONS).map(([page, list]) => (
              <div key={page} className="space-y-2">
                <h4 className="text-sm font-semibold">{PAGE_SECTION_LABELS[page] || page}</h4>
                <div className="space-y-1.5">
                  {list.map((section, index) => {
                    const key = sectionKey(page, section.id);
                    const state = sectionValues[key] || { visible: true, order: index + 1 };
                    return (
                      <div key={key} className="flex items-center gap-3 rounded-md border border-border px-3 py-2">
                        <input
                          id={key}
                          type="checkbox"
                          checked={state.visible}
                          onChange={e => setSectionValue(key, { visible: e.target.checked })}
                          className="h-4 w-4 accent-current"
                        />
                        <label htmlFor={key} className="flex-1 text-sm">{section.label}</label>
                        <input
                          type="number"
                          min="1"
                          aria-label={`${section.label} order`}
                          value={state.order}
                          onChange={e => setSectionValue(key, { order: e.target.value })}
                          className={`${inputClass} w-20`}
                        />
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>

          {GROUPS.map(group => (
            <div key={group.title} className="bg-card border border-border rounded-xl p-6 space-y-5">
              <h3 className="font-heading text-lg font-semibold">{group.title}</h3>
              {group.fields.map(field => renderField(group, field))}
              {group.note && <p className="text-xs text-muted-foreground">{group.note}</p>}
            </div>
          ))}
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-gold text-white dark:text-navy font-semibold text-sm rounded-md hover:bg-gold/90 transition-colors disabled:opacity-60"
          >
            <Save className="w-4 h-4" /> {saving ? 'Saving…' : 'Save Changes'}
          </button>
        </form>
      )}
    </div>
  );
}

