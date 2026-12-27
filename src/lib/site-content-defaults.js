// Default text for pages. The CMS overrides these values when rows exist.

export const DEFAULT_TITLES = [
  'Lecturer',
  'Geophysicist',
  'GIS Specialist',
  'Researcher',
  'Consultant',
  'Software Developer',
  'Trainer',
];

export const DEFAULT_HERO = {
  siteName: 'Dr. Abel U. OSAGIE',
  titles: DEFAULT_TITLES.join(';'),
  institution: 'University of Abuja, Nigeria',
  openingMessage:
    'Welcome to my personal academic and professional website. I am passionate about advancing knowledge through teaching, research, innovation, and professional consultancy. My work spans Geophysics, Geographic Information Systems (GIS), Remote Sensing, Data Analytics, Educational Technology, Scientific Programming, and Digital Solutions Development. This platform provides access to my publications, research projects, maps, software solutions, training opportunities, and professional services. I welcome collaborations, consultancy engagements, research partnerships, and capacity-building opportunities.',
};

// Name, title and photo. Used on the Home hero, the About page and the Publications page.
export const DEFAULT_IDENTITY = {
  fullName: 'Dr. Abel U. Osagie',
  roleLine: 'Associate Professor of Applied Geophysics',
  department: 'Department of Physics, University of Abuja',
  photoUrl: '',
  photoAlt: 'Dr. Abel Uyimwen Osagie',
  quote: '“A good life is one inspired by love and guided by knowledge”',
};

// Menu labels in the top bar.
export const DEFAULT_NAV = {
  home: 'Home',
  about: 'About',
  publications: 'Publications',
  gallery: 'Gallery',
  software: 'Software',
  studentTools: 'Student Tools',
  services: 'Services',
  contact: 'Contact',
};

// Button labels under the Home hero text.
export const DEFAULT_HERO_BUTTONS = {
  publications: 'View Publications',
  gallery: 'Explore Gallery',
  services: 'View Services',
  contact: 'Contact Me',
};

// Headings and small labels on the About page.
export const DEFAULT_ABOUT_LABELS = {
  headline: 'Geophysicist, educator and university leader.',
  readWork: 'Read his work',
  getInTouch: 'Get in touch',
  educationTitle: 'Education',
  educationLead: 'Degrees and certificates from Benin City, Abuja, South Korea and Malaysia.',
  careerTitle: 'Career',
  careerLead: 'Teaching, leadership and service at the University of Abuja.',
  supervisionTitle: 'Supervision & Examination',
  supervisionLead: 'Postgraduate theses supervised and examined.',
  teachingTitle: 'Teaching & Associations',
  teachingLead: 'Courses taught, professional membership and research interests.',
  serviceTitle: 'Service & Committees',
  serviceLead: 'Conferences, workshops and university appointments.',
  academicRank: 'Academic rank',
  adminResponsibilities: 'Administrative responsibilities',
  postgraduateSupervision: 'Postgraduate supervision',
  internalExamination: 'Internal examination',
  undergraduateCourses: 'Undergraduate courses',
  postgraduateCourses: 'Postgraduate courses',
  associations: 'Professional associations',
  researchInterests: 'Research interests',
  conferences: 'Conferences organised / attended',
  workshops: 'Workshops',
  appointments: 'Community service — appointments',
  selectInterest: 'Select an interest above to read more.',
};

export const DEFAULT_STATS = {
  teachingYears: { value: '20', suffix: '+', label: 'Years Teaching' },
  publicationsCount: { value: '40', suffix: '+', label: 'Publications' },
  softwareToolsCount: { value: '30', suffix: '+', label: 'Software Tools' },
  countriesServed: { value: '8', suffix: '+', label: 'Countries Served' },
};

// Home stats bar cards. The admin edits the list in Site Content.
export const DEFAULT_STAT_ITEMS = [
  { value: '20', suffix: '+', label: 'Years Teaching' },
  { value: '40', suffix: '+', label: 'Publications' },
  { value: '30', suffix: '+', label: 'Software Tools' },
  { value: '8', suffix: '+', label: 'Countries Served' },
];

export const DEFAULT_STATS_TEXT = DEFAULT_STAT_ITEMS
  .map(item => `${item.value} | ${item.suffix} | ${item.label}`)
  .join('\n');

// Service choices for the Contact form. One item per line in the sheet.
export const DEFAULT_SERVICE_OPTIONS = {
  services: [
    'GIS & Mapping',
    'Geophysical Surveys',
    'Data Analytics',
    'Consultancy',
    'Training & Capacity Building',
    'Conference Management',
    'Project Management',
    'Web Design',
    'Software Development',
    'GIS Fundamentals Training',
    'Remote Sensing Training',
    'Python for Geoscientists Training',
    'Other',
  ].join('\n'),
};

export const DEFAULT_FREE_QTI_POINTS = [
  'Supports multiple question types',
  'LMS-compatible export',
  'Batch processing',
  'Automatic formatting',
  'Error validation',
];

export const DEFAULT_FREE_QTI_TEXT = { points: DEFAULT_FREE_QTI_POINTS.join('\n') };

export const DEFAULT_ABOUT = {
  biographyParagraph1:
    'Born in Benin City, Nigeria, where I spent childhood and teenage life. I also lived briefly in other parts of Nigeria. I benefited from a supporting family and from an environment of diverse culture and ideologies which provided opportunities for personal growth. My aim is to develop this approach to life and share it with others by my own positive example. I hope to inspire a creative and positive way of dealing with the various challenges that are part of our lives. The motto which sums up my approach to life is: <em>"A good life is one inspired by love and guided by knowledge"</em>.',
  teachingYears: '20+',
  teachingDescription:
    'Extensive experience teaching undergraduate and postgraduate courses in Physics and Geophysics, with a focus on practical applications, field methods, and computational techniques.',
};

export const DEFAULT_QUALIFICATIONS = [
  { degree: 'PhD', field: 'Geophysics', institution: 'Universiti Sains Malaysia', year: '2020' },
  { degree: 'MSc', field: 'Geophysics', institution: 'Gyeongsang National University, South Korea', year: '2012' },
  { degree: 'BSc', field: 'Physics', institution: 'University of Abuja, Nigeria', year: '2003' },
];

export const DEFAULT_ASSOCIATIONS = [
  { name: 'Nigeria Institute of Physics (MNIP)' },
  { name: 'Society of Exploration Geophysicists (SEG)' },
  { name: 'Society of Geophysicists and Computational Geoscientists (SGCG)' },
];

export const DEFAULT_INTERESTS = [
  {
    name: 'Seismology',
    description:
      'Studying earthquakes and seismic wave propagation to better understand Earth\'s internal structure and dynamics. This involves analyzing earthquake records, monitoring fault activity, and estimating seismic hazards to support earthquake-resistant design and disaster preparedness. It also offers insight into how stress accumulates and is released within the crust.',
  },
  {
    name: 'Seismic Tomography',
    description:
      'Imaging the Earth\'s interior by inverting seismic travel times and waveforms for velocity structure. These models reveal sub-surface features such as subduction zones, mantle plumes, and crustal heterogeneities. The resulting images help constrain geological models and improve the interpretation of tectonic processes over broad regions.',
  },
  {
    name: 'Hydrogeophysics',
    description:
      'Applying geophysical methods to characterize aquifers and map subsurface water resources. Electrical resistivity, electromagnetic, and seismic techniques are integrated to estimate aquifer geometry, porosity, and water quality. This non-invasive approach reduces drilling costs and supports sustainable groundwater management.',
  },
  {
    name: 'Groundwater Exploration',
    description:
      'Locating and assessing groundwater reserves using non-invasive surface geophysical techniques. Combining geological knowledge with geophysical surveys and hydrogeological data helps identify promising borehole sites. This is especially valuable in semi-arid regions where reliable water supply is critical for communities and agriculture.',
  },
  {
    name: 'GIS',
    description:
      'Integrating spatial data and mapping tools for resource assessment, hazard analysis, and decision support. GIS enables layered analysis of geological, environmental, and demographic information to reveal patterns and relationships. It provides a powerful platform for visualizing complex spatial problems and guiding policy and planning decisions.',
  },
  {
    name: 'Remote Sensing',
    description:
      'Using satellite and aerial imagery to observe land cover, environmental change, and natural resources. Multispectral and radar datasets are analyzed to detect deforestation, urbanization, flooding, and mineral alteration zones. This provides broad, repeatable coverage that complements ground-based observations at regional scales.',
  },
  {
    name: 'Environmental Geophysics',
    description:
      'Detecting contamination and monitoring subsurface environmental conditions with geophysical surveys. Geophysical signatures help locate contaminant plumes, assess landfill integrity, and track groundwater quality over time. This supports environmental regulation, remediation planning, and the protection of sensitive ecosystems.',
  },
  {
    name: 'Potential Field Methods',
    description:
      'Interpreting gravity and magnetic data to map geological structures and mineral deposits. Because these methods respond to density and magnetic susceptibility contrasts, they are ideal for regional reconnaissance in basement terrains. They are widely used in mineral and oil exploration as well as in crustal-scale tectonic studies.',
  },
  {
    name: 'Scientific Programming',
    description:
      'Developing computational tools and scripts to model physical processes and process geophysical data. Programming in Python and related languages enables automation, efficient data handling, and reproducible research workflows. It bridges the gap between theoretical geophysics and practical, quantitative analysis.',
  },
  {
    name: 'Educational Technology',
    description:
      'Improving STEM teaching and learning through digital platforms, simulations, and e-learning tools. Interactive visualizations and virtual laboratories make abstract geophysical concepts more accessible and engaging. This work also explores how technology can widen access to quality education regardless of location.',
  },
];

export const DEFAULT_SERVICES_TEXT = {
  servicesHeading: 'Services',
  servicesSubtitle: 'Free tools, training, and professional consultancy spanning GIS, geophysics, data analytics, and research support.',
  freeHeading: 'Free Services',
  freeSubtitle: 'Tools available to everyone at no cost',
  qtiTitle: 'Convert Texts to QTI',
  qtiDescription:
    'Converts plain text questions into QTI (Question & Test Interoperability) format for Learning Management Systems.',
  proHeading: 'Professional Services',
  proSubtitle: 'Comprehensive solutions spanning research, technology, training, and consultancy',
  ctaHeading: 'Let’s discuss your project',
  ctaSubtitle: 'Tell me what you need. I will reply with a clear plan, a fair price and the next step.',
};

export const DEFAULT_HOME_TOOLS = {
  heading: 'Tools for my students',
  subtitle:
    'Easy digital tools to help my students learn, practise and manage their coursework.',
};

export const DEFAULT_HOME_FEATURED_PUBLICATIONS = {
  eyebrow: 'Recent Research',
  heading: 'Featured Publications',
};

export const DEFAULT_HOME_FEATURED_GALLERY = {
  eyebrow: 'Cartography Showcase',
  heading: 'Featured Maps',
};

export const DEFAULT_TRAINING_SECTION = {
  heading: 'Training Programmes',
  subtitle: 'Professional development and capacity building opportunities',
};

export const DEFAULT_SOFTWARE_PAGE = {
  heading: 'Software',
  subtitle: 'Research and academic software tools, with web interfaces where available.',
};

export const DEFAULT_STUDENT_TOOLS = {
  heading: 'Student Tools',
  subtitle: 'Resources and tutorial videos',
};

export const DEFAULT_GALLERY_PAGE = {
  heading: 'Map Gallery',
  subtitle: 'A curated collection of maps produced using ArcGIS, QGIS, Generic Mapping Tools (GMT) and other spatial analysis platforms',
};

export const DEFAULT_PUBLICATIONS_PAGE = {
  heading: 'Publications',
  subtitle: 'Peer-reviewed research spanning geophysics, remote sensing, and applied physics',
};

export const DEFAULT_SERVICES_OVERVIEW = {
  heading: 'Services',
  subtitle: 'Professional services spanning academia, industry, and technology',
};

export const DEFAULT_TERMS = {
  heading: 'Terms of Service',
  subtitle: 'Legal terms governing the use of this website and its content',
  copyright: '© 2026 Dr. Abel U. Osagie. All rights reserved. This website and its original content, including but not limited to text, graphics, logos, images, maps, software, and design elements, are protected by international copyright laws.',
  intellectualProperty: '<p>All intellectual property rights in this website and its content are owned by Dr. Abel U. Osagie and Capacity Building and Support (CBS). This includes:</p><ul><li>Academic publications and research outputs</li><li>GIS maps, cartographic materials, and spatial analyses</li><li>Software tools and applications</li><li>Training materials and educational content</li><li>Website design, layout, and visual elements</li><li>Photographs, images, and multimedia content</li></ul>',
  prohibitedActivities: '<p>Without prior written consent from Dr. Abel U. Osagie, you may NOT:</p><ul><li>Copy, reproduce, or duplicate any content from this website</li><li>Scrape, extract, or systematically download website content</li><li>Use automated tools (bots, crawlers) to access or copy content</li><li>Modify, adapt, or create derivative works from any content</li><li>Redistribute, publish, or publicly display any content</li><li>Remove or alter any copyright notices or watermarks</li><li>Frame or embed this website\'s content on other sites</li><li>Use this website\'s content for commercial purposes without authorization</li></ul>',
  authorizedUse: "You may view and interact with this website for personal, non-commercial purposes. Academic citation of published works is permitted provided proper attribution is given and a link to the original source is included. For any other use, please contact Dr. Abel U. Osagie for permission.",
  enforcement: "Unauthorized use of this website's content may constitute copyright infringement and will be pursued through legal action, including but not limited to DMCA takedown notices, cease and desist letters, and litigation. We actively monitor for unauthorized copying and reproduction of our content.",
  permissionContact: 'To request permission to use any content from this website, please contact:<br /><strong>Dr. Abel U. Osagie</strong><br />Email: <a href="mailto:abel.osagie@uniabuja.edu.ng" class="text-gold hover:underline">abel.osagie@uniabuja.edu.ng</a>',
  lastUpdated: 'Last updated: August 2026',
};

export const DEFAULT_CONTACT = {
  heading: 'Register Interest',
  subtitle: 'I welcome collaborations, research partnerships, and professional engagements',
  email: 'abel.osagie@uniabuja.edu.ng',
  whatsapp: '+234 8122 100 528',
  institution: 'University of Abuja, Nigeria',
  successMessage: 'Thank you for reaching out. I will respond within 24–48 hours.',
};

export const DEFAULT_FOOTER = {
  copyright: '© 2026 Capacity Building and Support (CBS). All rights reserved.',
  disclaimer:
    'This website and its content are protected by copyright law. Unauthorized copying, reproduction, or distribution of any part of this website is strictly prohibited.',
  creditName: 'Dr. Abel U. OSAGIE',
  socialLinks: [
    'LinkedIn | https://www.linkedin.com/in/abel-o-0a743063/',
    'ResearchGate | https://www.researchgate.net/profile/Abel-Osagie',
    'Google Scholar | https://scholar.google.com/citations?user=ia0zhwMAAAAJ&hl=en&authuser=1',
    'ORCID | https://orcid.org/0000-0002-8441-5793',
    'Academia.edu | https://uniabuja.academia.edu/AbelOsagie',
    'Scopus | https://www.scopus.com/authid/detail.uri?authorId=57221920908',
  ].join('\n'),
};
