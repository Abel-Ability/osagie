// Page sections that the admin can show, hide and reorder.
// Rows in the Site_Content tab with Page = "sections" and Section = <page key>
// override Visible (Value: yes/no) and Order. Empty or missing rows keep the defaults below.

export const PAGE_SECTIONS = {
  home: [
    { id: 'hero', label: 'Hero' },
    { id: 'stats', label: 'Stats bar' },
    { id: 'featured-publications', label: 'Featured publications' },
    { id: 'featured-gallery', label: 'Featured maps' },
    { id: 'services-overview', label: 'Services overview' },
    { id: 'featured-software', label: 'Student tools' },
  ],
  about: [
    { id: 'profile', label: 'Profile card and quote' },
    { id: 'biography', label: 'Biography (intro)' },
    { id: 'education', label: 'Education' },
    { id: 'career', label: 'Career' },
    { id: 'supervision', label: 'Supervision and examination' },
    { id: 'teaching', label: 'Teaching and associations' },
    { id: 'service', label: 'Service and committees' },
  ],
  publications: [
    { id: 'header', label: 'Page heading' },
    { id: 'profile', label: 'Profile card' },
    { id: 'body', label: 'Scholar chart, filters and list' },
  ],
  gallery: [
    { id: 'header', label: 'Page heading' },
    { id: 'intro', label: 'Intro text and categories' },
    { id: 'grid', label: 'Image grid' },
  ],
  software: [
    { id: 'header', label: 'Page heading' },
    { id: 'tools', label: 'Tool cards' },
  ],
  services: [
    { id: 'header', label: 'Page heading' },
    { id: 'cards', label: 'Service cards' },
    { id: 'training', label: 'Training programmes' },
    { id: 'cta', label: 'Bottom call to action' },
  ],
  'student-tools': [
    { id: 'header', label: 'Page heading' },
    { id: 'tools', label: 'Course / training participation' },
    { id: 'courses', label: 'Courses' },
    { id: 'videos', label: 'Tutorial videos' },
  ],
  contact: [
    { id: 'form', label: 'Contact form' },
    { id: 'details', label: 'Contact details' },
  ],
  terms: [
    { id: 'copyright', label: 'Copyright notice' },
    { id: 'intellectual-property', label: 'Intellectual property' },
    { id: 'prohibited', label: 'Prohibited activities' },
    { id: 'authorized-use', label: 'Authorized use' },
    { id: 'enforcement', label: 'Enforcement' },
    { id: 'permission', label: 'Request permission' },
  ],
};

export const PAGE_SECTION_LABELS = {
  home: 'Home',
  about: 'About',
  publications: 'Publications',
  gallery: 'Gallery',
  software: 'Software',
  services: 'Services',
  'student-tools': 'Student Tools',
  contact: 'Contact',
  terms: 'Terms of Service',
};
