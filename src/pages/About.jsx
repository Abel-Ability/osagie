import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
const MotionLink = motion(Link);
import portrait from '@/assets/Abel_Osagie.jpeg';
import '@/styles/about-editorial.css';
import AcademicProfileLinks from '@/components/shared/AcademicProfileLinks';
import {
  useSiteContent,
  useCmsItems,
  normalizeQualification,
  normalizeAssociation,
  normalizeInterest,
} from '@/lib/cms-client';
import {
  DEFAULT_ABOUT,
  DEFAULT_QUALIFICATIONS,
  DEFAULT_ASSOCIATIONS,
  DEFAULT_INTERESTS,
} from '@/lib/site-content-defaults';
import {
  ABOUT_INTRO_PARAGRAPHS,
  WORKING_EXPERIENCE,
  ADMINISTRATIVE_RESPONSIBILITIES,
  POSTGRADUATE_SUPERVISION,
  INTERNAL_EXAMINATION,
  COURSES_UNDERGRADUATE,
  COURSES_POSTGRADUATE,
  BOOK_CHAPTERS,
  CONFERENCES,
  WORKSHOPS,
  APPOINTMENTS,
} from '@/lib/about-data';

const assetUrl = (path) => `${import.meta.env.BASE_URL || '/'}${path.replace(/^\//, '')}`;

const fadeUp = {
  hidden: { opacity: 0, y: 40 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.8, ease: [0.22, 1, 0.36, 1] } },
};

const stagger = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.08, delayChildren: 0.15, duration: 0.6, ease: [0.22, 1, 0.36, 1] },
  },
};

const item = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

function parseList(raw) {
  return String(raw || '')
    .split('\n')
    .map(s => s.trim())
    .filter(Boolean)
    .map(s => s.split('|').map(p => p.trim()));
}

function groupList(rows) {
  const map = new Map();
  rows.forEach(([session, title, by]) => {
    if (!session || !title) return;
    if (!map.has(session)) map.set(session, []);
    map.get(session).push({ title, by });
  });
  return Array.from(map.entries()).map(([session, theses]) => ({ session, theses }));
}

function getField(data, label) {
  return (data || {})[label] || '';
}

function Block({ id, index, title, lead, children }) {
  return (
    <motion.section
      className="ae-block"
      id={id}
      variants={fadeUp}
      initial="hidden"
      animate="visible"
      whileInView="visible"
      viewport={{ once: true, margin: '-120px' }}
    >
      <div className="ae-h">
        <span className="ae-mono ae-label">{index}</span>
        <h2 className="ae-h2">{title}</h2>
        {lead && <p className="ae-h-lead">{lead}</p>}
      </div>
      <div>{children}</div>
    </motion.section>
  );
}

function ThesisGroups({ groups }) {
  return (
    <motion.div variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
      {groups.map(group => (
        <React.Fragment key={group.session}>
          <p className="ae-subhead">{group.session}</p>
          <ul className="ae-list">
            {group.theses.map((item, i) => (
              <motion.li key={i} variants={item} initial="hidden" animate="visible">
                <span className="ae-yr">{group.session.split('/')[0]}</span>
                <div>
                  <b>{item.title}</b>
                  <span className="ae-by">by {item.by}</span>
                </div>
              </motion.li>
            ))}
          </ul>
        </React.Fragment>
      ))}
    </motion.div>
  );
}

export default function About() {
  const [openInterest, setOpenInterest] = useState(null);
  const { data: aboutContent } = useSiteContent('about', '');
  const qualifications = useCmsItems('About_Qualifications', normalizeQualification, DEFAULT_QUALIFICATIONS);
  const associations = useCmsItems('About_Associations', normalizeAssociation, DEFAULT_ASSOCIATIONS);
  const researchInterests = useCmsItems('About_Interests', normalizeInterest, DEFAULT_INTERESTS);

  const aboutBio = useSiteContent('about', 'bio');
  const aboutQual = useSiteContent('about', 'qualifications');
  const aboutCareer = useSiteContent('about', 'career');
  const aboutAdmin = useSiteContent('about', 'administration');
  const aboutSupervision = useSiteContent('about', 'supervision-examination');
  const aboutTeaching = useSiteContent('about', 'teaching');
  const aboutService = useSiteContent('about', 'service');

  const bioPara1 = aboutContent.biographyParagraph1 || DEFAULT_ABOUT.biographyParagraph1;
  const bioPara2 = aboutContent.biographyParagraph2 || DEFAULT_ABOUT.biographyParagraph2;
  const teachingYears = aboutContent.teachingYears || DEFAULT_ABOUT.teachingYears;

  const storyMap = aboutBio.data || {};
  const storyParagraphs = [
    getField(storyMap, 'storyParagraph1'),
    getField(storyMap, 'storyParagraph2'),
    getField(storyMap, 'storyParagraph3'),
  ].filter(Boolean);
  const introParagraphs = storyParagraphs.length ? storyParagraphs : ABOUT_INTRO_PARAGRAPHS;

  const additionalQuals = parseList(getField(aboutQual.data, 'additionalQualifications')).map(
    ([degree, field, institution, year]) => ({ degree, field, institution, year })
  );

  const careerRows = parseList(getField(aboutCareer.data, 'workingExperience'));
  const workingExperience = careerRows.length
    ? careerRows.map(([period, role, place]) => ({ period, role, place }))
    : WORKING_EXPERIENCE;
  const adminRows = parseList(getField(aboutAdmin.data, 'adminResponsibilities'));
  const adminResponsibilities = adminRows.length
    ? adminRows.map(([period, role, place]) => ({ period, role, place }))
    : ADMINISTRATIVE_RESPONSIBILITIES;

  const postgraduateSupervision =
    parseList(getField(aboutSupervision.data, 'postgraduateSupervision')).length > 0
      ? groupList(parseList(getField(aboutSupervision.data, 'postgraduateSupervision')))
      : POSTGRADUATE_SUPERVISION;
  const internalExamination =
    parseList(getField(aboutSupervision.data, 'internalExamination')).length > 0
      ? groupList(parseList(getField(aboutSupervision.data, 'internalExamination')))
      : INTERNAL_EXAMINATION;

  const teachingMap = aboutTeaching.data || {};
  const undergraduateCourses =
    parseList(getField(teachingMap, 'undergraduateCourses')).length > 0
      ? parseList(getField(teachingMap, 'undergraduateCourses'))
      : COURSES_UNDERGRADUATE;
  const postgraduateCourses =
    parseList(getField(teachingMap, 'postgraduateCourses')).length > 0
      ? parseList(getField(teachingMap, 'postgraduateCourses'))
      : COURSES_POSTGRADUATE;

  const serviceMap = aboutService.data || {};
  const [bYear, bTitle, bAuthors, bBook, bPages, bPublisher] = parseList(getField(serviceMap, 'bookChapter'))[0] || [];
  const bookChapters =
    bYear
      ? [{ year: bYear, title: bTitle, authors: bAuthors, book: bBook, pages: bPages, publisher: bPublisher }]
      : BOOK_CHAPTERS;
  const conferences =
    parseList(getField(serviceMap, 'conferences')).length > 0
      ? parseList(getField(serviceMap, 'conferences'))
      : CONFERENCES;
  const workshops =
    parseList(getField(serviceMap, 'workshops')).length > 0
      ? parseList(getField(serviceMap, 'workshops'))
      : WORKSHOPS;
  const apptRows = parseList(getField(serviceMap, 'appointments'));
  const apptMap = new Map();
  apptRows.forEach(([year, committee]) => {
    if (!apptMap.has(year)) apptMap.set(year, []);
    apptMap.get(year).push(committee);
  });
  const appointments = apptRows.length ? Array.from(apptMap.entries()).map(([year, committees]) => ({ year, committees })) : APPOINTMENTS;

  const activeInterest = researchInterests.find(i => i.name === openInterest);

  return (
    <div className="ae-page">
      <motion.header className="ae-hero" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.8 }}>
        <img className="ae-hero-bg" src={assetUrl('/services/geophysical-surveys.jpg')} alt="" aria-hidden="true" />
        <div className="ae-hero-shade" aria-hidden="true" />
        <div className="ae-hero-inner">
          <motion.div className="ae-crumbs ae-mono" variants={item} initial="hidden" animate="visible">
            <Link to="/">Home</Link>
            <span>/</span>
            <span aria-current="page">About</span>
            <span className="ae-idx ae-label">01</span>
          </motion.div>

          <div className="ae-hero-main">
            <motion.h1 className="ae-h1" variants={item} initial="hidden" animate="visible">
              Abel U. Osagie
            </motion.h1>
            <div className="ae-hero-side">
              <motion.p className="ae-hero-role ae-mono" variants={item} initial="hidden" animate="visible" style={{ delay: 0.1 }}>
                Dr. Abel Uyimwen Osagie
              </motion.p>
              <motion.p className="ae-hero-lead" variants={item} initial="hidden" animate="visible" style={{ delay: 0.18 }}>
                Associate Professor of Geophysics, University of Abuja, Nigeria.
              </motion.p>
              <MotionLink
                to="/publications"
                className="ae-btn dark"
                variants={item}
                initial="hidden"
                animate="visible"
                style={{ delay: 0.3 }}
              >
                Read the work <span>↘</span>
              </MotionLink>
            </div>
          </div>

          <motion.div className="ae-facts" style={{ '--ae-n': 4 }} variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            <div className="ae-fact">
              <span className="ae-fact-k ae-mono">Qualifications</span>
              <span className="ae-fact-num">{String(qualifications.length + additionalQuals.length).padStart(2, '0')}</span>
              <span className="ae-fact-txt">Degrees &amp; certificates</span>
            </div>
            <div className="ae-fact">
              <span className="ae-fact-k ae-mono">Years teaching</span>
              <span className="ae-fact-num">{teachingYears}</span>
              <span className="ae-fact-txt">University of Abuja</span>
              <span className="ae-fact-note">Graduate Assistant to Associate Professor</span>
            </div>
            <div className="ae-fact">
              <span className="ae-fact-k ae-mono">Theses</span>
              <span className="ae-fact-num">{String(
                postgraduateSupervision.reduce((n, g) => n + g.theses.length, 0) +
                  internalExamination.reduce((n, g) => n + g.theses.length, 0)
              ).padStart(2, '0')}</span>
              <span className="ae-fact-txt">Supervised &amp; examined</span>
              <span className="ae-fact-note">PhD and MSc</span>
            </div>
            <a href="#education" className="ae-fact">
              <span className="ae-fact-k ae-mono">Education</span>
              <span className="ae-fact-num">05</span>
              <span className="ae-fact-txt">Degrees &amp; certificates</span>
              <span className="ae-arr">↘</span>
            </a>
          </motion.div>
        </div>
      </motion.header>

      <div className="ae-body">
        <motion.section className="ae-intro" id="biography" variants={fadeUp} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
          <figure className="ae-portrait">
            <motion.img src={portrait} alt="Dr. Abel Uyimwen Osagie" layout="initial" />
            <figcaption className="ae-mono">Associate Professor of Geophysics · University of Abuja</figcaption>
          </figure>
          <div className="ae-text">
            <motion.p className="ae-big" variants={item} initial="hidden" animate="visible" style={{ delay: 0.1 }}>
              Geophysicist, educator and university leader.
            </motion.p>
            <div className="ae-prose">
              {introParagraphs.map((text, i) => (
                <motion.p key={i} variants={item} initial="hidden" animate="visible" style={{ delay: 0.2 + i * 0.08 }}>
                  {text}
                </motion.p>
              ))}
              <motion.p variants={item} initial="hidden" animate="visible" style={{ delay: 0.35 }} dangerouslySetInnerHTML={{ __html: bioPara1 }} />
              <motion.p variants={item} initial="hidden" animate="visible" style={{ delay: 0.42 }} dangerouslySetInnerHTML={{ __html: bioPara2 }} />
            </div>
            <motion.div className="ae-ctas" variants={item} initial="hidden" animate="visible" style={{ delay: 0.5 }}>
              <Link to="/publications" className="ae-btn">Read his work <span>↘</span></Link>
              <Link to="/contact" className="ae-btn">Get in touch <span>↘</span></Link>
            </motion.div>
          </div>
        </motion.section>

        <div className="ae-gallery">
          <motion.figure variants={item} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }} className="wide">
            <img src={assetUrl('/services/geophysical-surveys.jpg')} alt="Geophysical field surveys" />
            <figcaption className="ae-mono">[01] Geophysical field surveys and subsurface investigation</figcaption>
          </motion.figure>
          <motion.figure variants={item} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true, delay: 0.08 }} className="tall">
            <img src={assetUrl('/services/gis-mapping.jpg')} alt="GIS and spatial mapping" />
            <figcaption className="ae-mono">[02] GIS, remote sensing and spatial analysis</figcaption>
          </motion.figure>
        </div>

        <Block id="education" index="02" title="Education" lead="Degrees and certificates from Benin City, Abuja, South Korea and Malaysia.">
          <motion.ul className="ae-list" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {qualifications.map((q, i) => (
              <motion.li key={`q-${i}`} variants={item}>
                <span className="ae-yr">{q.year}</span>
                <div>
                  <b>{q.degree}, {q.field}</b>
                  <span className="ae-sub">{q.institution}</span>
                </div>
              </motion.li>
            ))}
            {additionalQuals.map(q => (
              <motion.li key={q.degree} variants={item}>
                <span className="ae-yr">{q.year}</span>
                <div>
                  <b>{q.degree}</b>
                  <span className="ae-sub">{q.institution}</span>
                </div>
              </motion.li>
            ))}
          </motion.ul>
        </Block>

        <Block id="career" index="03" title="Career" lead="Teaching, leadership and service at the University of Abuja.">
          <p className="ae-subhead">Academic rank</p>
          <motion.ul className="ae-list" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {workingExperience.map(item => (
              <motion.li key={item.role} variants={item}>
                <span className="ae-yr">{item.period}</span>
                <div>
                  <b>{item.role}</b>
                  <span className="ae-sub">{item.place}</span>
                </div>
              </motion.li>
            ))}
          </motion.ul>
          <p className="ae-subhead">Administrative responsibilities</p>
          <motion.ul className="ae-list compact" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {adminResponsibilities.map(item => (
              <motion.li key={item.role} variants={item}>
                <span className="ae-yr">{item.period}</span>
                <div>
                  <b>{item.role}</b>
                  <span className="ae-sub">{item.place}</span>
                </div>
              </motion.li>
            ))}
          </motion.ul>
        </Block>

        <Block id="supervision" index="04" title="Supervision & Examination" lead="Postgraduate theses supervised and examined.">
          <p className="ae-subhead">Postgraduate supervision</p>
          <ThesisGroups groups={postgraduateSupervision} />
          <p className="ae-subhead">Internal examination</p>
          <ThesisGroups groups={internalExamination} />
        </Block>

        <Block id="teaching" index="05" title="Teaching & Associations" lead="Courses taught, professional membership and research interests.">
          <p className="ae-subhead">Undergraduate courses</p>
          <motion.ul className="ae-pills" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {undergraduateCourses.map(course => <motion.li key={course} variants={item}>{course}</motion.li>)}
          </motion.ul>
          <p className="ae-subhead">Postgraduate courses</p>
          <motion.ul className="ae-pills" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {postgraduateCourses.map(course => <motion.li key={course} variants={item}>{course}</motion.li>)}
          </motion.ul>
          <p className="ae-subhead">Professional associations</p>
          <motion.ul className="ae-list compact" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {associations.map((a, i) => (
              <motion.li key={a.id || i} variants={item}>
                <span className="ae-yr">Member</span>
                <div><b>{a.name}</b></div>
              </motion.li>
            ))}
          </motion.ul>
          <p className="ae-subhead">Research interests</p>
          <div className="ae-interest-buttons">
            {researchInterests.map(interest => (
              <button
                type="button"
                key={interest.name}
                aria-pressed={openInterest === interest.name}
                onClick={() => setOpenInterest(openInterest === interest.name ? null : interest.name)}
              >
                {interest.name}
              </button>
            ))}
          </div>
          {activeInterest ? (
            <motion.div className="ae-interest-panel" variants={item} initial="hidden" animate="visible" aria-live="polite">
              <strong>{activeInterest.name}</strong>
              <p>{activeInterest.description}</p>
            </motion.div>
          ) : (
            <motion.p variants={item} initial="hidden" animate="visible" className="ae-h-lead">
              Select an interest above to read more.
            </motion.p>
          )}
        </Block>

        <Block id="service" index="06" title="Service & Committees" lead="Book chapters, conferences, workshops and university appointments.">
          <p className="ae-subhead">Contribution to books</p>
          <motion.ul className="ae-list compact" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {bookChapters.map(ch => (
              <motion.li key={ch.title} variants={item}>
                <span className="ae-yr">{ch.year}</span>
                <div>
                  <b>{ch.title}</b>
                  <span className="ae-sub">{ch.authors}</span>
                  <span className="ae-sub"><em>In {ch.book}</em> ({ch.pages}), {ch.publisher}</span>
                </div>
              </motion.li>
            ))}
          </motion.ul>
          <p className="ae-subhead">Conferences organised / attended</p>
          <motion.ul className="ae-list compact" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {conferences.map((c, i) => (
              <motion.li key={i} variants={item}>
                <span className="ae-yr">Conference</span>
                <div><b>{c}</b></div>
              </motion.li>
            ))}
          </motion.ul>
          <p className="ae-subhead">Workshops</p>
          <motion.ul className="ae-list compact" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
            {workshops.map((w, i) => (
              <motion.li key={i} variants={item}>
                <span className="ae-yr">Workshop</span>
                <div><b>{w}</b></div>
              </motion.li>
            ))}
          </motion.ul>
          <p className="ae-subhead">Community service — appointments</p>
          {appointments.map(group => (
            <React.Fragment key={group.year}>
              <p className="ae-subhead">{group.year}</p>
              <motion.ul className="ae-list compact" variants={stagger} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
                {group.committees.map((committee, i) => (
                  <motion.li key={i} variants={item}>
                    <span className="ae-yr">{group.year}</span>
                    <div><b>{committee}</b></div>
                  </motion.li>
                ))}
              </motion.ul>
            </React.Fragment>
          ))}
        </Block>

        <Block id="profiles" index="07" title="Academic Profiles" lead="Find my scholarly records and profiles elsewhere.">
          <div className="ae-profiles">
            <AcademicProfileLinks />
          </div>
        </Block>

        <nav className="ae-index ae-mono" aria-label="About sections">
          <a href="#biography">[01] Biography</a>
          <a href="#education">[02] Education</a>
          <a href="#career">[03] Career</a>
          <a href="#supervision">[04] Supervision</a>
          <a href="#teaching">[05] Teaching &amp; Associations</a>
          <a href="#service">[06] Service &amp; Committees</a>
          <a href="#profiles">[07] Academic Profiles</a>
        </nav>
      </div>
    </div>
  );
}
