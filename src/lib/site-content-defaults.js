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

export const DEFAULT_STATS = {
  teachingYears: { value: '20', suffix: '+', label: 'Years Teaching' },
  publicationsCount: { value: '40', suffix: '+', label: 'Publications' },
  softwareToolsCount: { value: '30', suffix: '+', label: 'Software Tools' },
  countriesServed: { value: '8', suffix: '+', label: 'Countries Served' },
};

export const DEFAULT_ABOUT = {
  biographyParagraph1:
    'Born in Benin City, Nigeria, where I spent childhood and teenage life. I also lived briefly in other parts of Nigeria. I benefited from a supporting family and from an environment of diverse culture and ideologies which provided opportunities for personal growth. My aim is to develop this approach to life and share it with others by my own positive example. I hope to inspire a creative and positive way of dealing with the various challenges that are part of our lives. The motto which sums up my approach to life is: <em>"A good life is one inspired by love and guided by knowledge"</em>.',
  biographyParagraph2:
    'I resonate strongly with the words of Dr. John G. Hibben that "Education is the ability to meet life\'s situations." Since education is a transformative process, I believe in fostering an inclusive and stimulating learning environment that inspires intellectual curiosity and critical thinking. I am committed to cultivating a deep understanding of the natural world and inspiring a passion for scientific inquiry.',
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
};
