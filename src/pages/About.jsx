import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
const MotionLink = motion(Link);
import portrait from '@/assets/Abel_Osagie.jpeg';
import '@/styles/about-editorial.css';
import AcademicProfileLinks from '@/components/shared/AcademicProfileLinks';
import {
  useSiteContent,
  useTextMap,
  useSectionSettings,
  useCmsItems,
  normalizeQualification,
  normalizeAssociation,
  normalizeInterest,
} from '@/lib/cms-client';
import {
  DEFAULT_ABOUT,
  DEFAULT_ABOUT_LABELS,
  DEFAULT_IDENTITY,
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
  CONFERENCES,
  WORKSHOPS,
  APPOINTMENTS,
} from '@/lib/about-data';

const assetUrl = (path) => `${import.meta.env.BASE_URL || '/'}${path.replace(/^\//, '')}`;

const fadeUp = {
  hidden: { opacity: 0, y: 40 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.8, ease: [0.22, 1, 0.36, 1] } },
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

function Block({ id, index, title, lead, children, col, visible = true, order = 0 }) {
  if (!visible) return null;
  return (
    <motion.section
      className="ae-card ae-block"
      id={id}
      style={{ ...(col ? { gridColumn: col } : {}), order }}
      variants={fadeUp}
      initial="hidden"
      animate="visible"
      whileInView="visible"
      viewport={{ once: true, margin: '-120px' }}
    >
      <div className="ae-h">
        <h2 className="ae-h2">{title}</h2>
        {lead && <p className="ae-h-lead">{lead}</p>}
      </div>
      <div>{children}</div>
    </motion.section>
  );
}

function ThesisGroups({ groups }) {
  return (
    <motion.div>
      {groups.map(group => (
        <React.Fragment key={group.session}>
          <p className="ae-subhead">{group.session}</p>
          <ul className="ae-list compact ae-tl">
            {group.theses.map((item, i) => (
              <li key={i}>
                <span className="ae-yr">{group.session.split('/')[0]}</span>
                <div>
                  <b>{item.title}</b>
                  <span className="ae-by">by {item.by}</span>
                </div>
              </li>
            ))}
          </ul>
        </React.Fragment>
      ))}
    </motion.div>
  );
}

export default function About() {
  const [openInterest, setOpenInterest] = useState(null);
  const [stuck, setStuck] = useState(false);
  const pcMarkRef = useRef(null);
  const bioRef = useRef(null);
  const pcRef = useRef(null);
  const [typingIndex, setTypingIndex] = useState(0);
  const { isVisible, sections: aboutSections } = useSectionSettings('about');
  const sectionOrder = sectionId => aboutSections.find(section => section.id === sectionId)?.order ?? 0;
  const { values: identity } = useTextMap('site', 'identity', DEFAULT_IDENTITY);
  const { values: labels } = useTextMap('about', 'labels', DEFAULT_ABOUT_LABELS);
  const photoUrl = identity.photoUrl || portrait;
  const headline = labels.headline;
  useEffect(() => {
    const interval = setInterval(() => {
      setTypingIndex(prev => Math.min(prev + 1, headline.length));
    }, 80);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const update = () => {
      const mark = pcMarkRef.current;
      if (!mark) return;
      const bar = parseInt(getComputedStyle(document.documentElement).getPropertyValue('--bar')) || 64;
      setStuck(window.innerWidth > 860 && window.scrollY > 0 && mark.getBoundingClientRect().top < bar + 21);
    };
    let raf = 0;
    const onScroll = () => {
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        update();
      });
    };
    update();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    return () => {
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
    };
  }, []);

  useEffect(() => {
    const pc = pcRef.current;
    const bio = bioRef.current;
    if (!pc || !bio) return;
    const updateHeight = () => {
      if (window.innerWidth <= 860) { pc.style.minHeight = ''; pc.style.maxHeight = ''; return; }
      if (stuck) { pc.style.minHeight = ''; pc.style.maxHeight = ''; return; }
      pc.style.minHeight = bio.offsetHeight + 'px';
      pc.style.maxHeight = bio.offsetHeight + 'px';
    };
    updateHeight();
    const ro = new ResizeObserver(updateHeight);
    ro.observe(bio);
    window.addEventListener('resize', updateHeight);
    return () => { ro.disconnect(); window.removeEventListener('resize', updateHeight); };
  }, [stuck]);

  useEffect(() => {
    const els = document.querySelectorAll('.ae-tl, .ae-pills, .ae-interest-buttons, .ae-qual');
    const io = new IntersectionObserver(
      entries => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            Array.from(entry.target.children).forEach((child, i) => {
              child.style.setProperty('--i', String(i));
            });
            entry.target.classList.add('in');
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: '0px 0px -8% 0px' }
    );
    els.forEach(el => io.observe(el));
    return () => io.disconnect();
  }, []);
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
      <div className="ae-body">
        <div className="ae-layout">
          {isVisible('profile') && (
          <aside className="ae-side">
            <span ref={pcMarkRef} className="ae-pc-mark" />
            <div ref={pcRef} className={`ae-pc ${stuck ? 'stuck' : ''}`}>
              <div className="ae-pc-ban" aria-hidden="true" />
              <div className="ae-pc-in">
                <div className="ae-pc-top">
                  <div className="ae-pc-photo">
                    <img src={photoUrl} alt="" aria-hidden="true" className="ae-pc-photo-blur" />
                    <img src={photoUrl} alt={identity.photoAlt} className="ae-pc-photo-main" />
                  </div>
                  <h2 className="ae-pc-name">{identity.fullName}</h2>
                  <p className="ae-pc-role">{identity.roleLine}<br />{identity.department}</p>
                </div>
                <div className="ae-pc-fold">
                  <p className="ae-pc-quote">{identity.quote}</p>
                  <div className="ae-pc-stats">
                    <div><b>{String(qualifications.length + additionalQuals.length).padStart(2, '0')}</b><span>Degrees</span></div>
                    <div><b>{teachingYears}</b><span>Years teaching</span></div>
                    <div><b>{String(postgraduateSupervision.reduce((n, g) => n + g.theses.length, 0) + internalExamination.reduce((n, g) => n + g.theses.length, 0)).padStart(2, '0')}</b><span>Theses</span></div>
                  </div>
                  <div className="ae-pc-btns">
                    <Link to="/publications" className="ae-btn dark">Publications</Link>
                    <Link to="/contact" className="ae-btn">Contact</Link>
                  </div>
                  <div className="ae-pc-links">
                    <AcademicProfileLinks compact />
                  </div>
                </div>
              </div>
            </div>
          </aside>
          )}
          {isVisible('biography') && (
          <main className="ae-main">
        <motion.section ref={bioRef} className="ae-card ae-intro" id="biography" variants={fadeUp} initial="hidden" animate="visible" whileInView="visible" viewport={{ once: true }}>
          <div className="ae-text">
            <motion.p className="ae-big" style={{ delay: 0.1 }}>
              {headline.substring(0, typingIndex)}
              {typingIndex < headline.length && <span className="ae-typewriter-cursor">|</span>}
            </motion.p>
            <div className="ae-prose">
              {introParagraphs.map((text, i) => (
                <motion.p key={i} style={{ delay: 0.2 + i * 0.08 }}>
                  {text}
                </motion.p>
              ))}
              <motion.p style={{ delay: 0.35 }} dangerouslySetInnerHTML={{ __html: bioPara1 }} />
            </div>
            <motion.div className="ae-ctas" style={{ delay: 0.5 }}>
              <Link to="/publications" className="ae-btn">{labels.readWork} <span>↘</span></Link>
              <Link to="/contact" className="ae-btn">{labels.getInTouch} <span>↘</span></Link>
            </motion.div>
          </div>
        </motion.section>
          </main>
          )}
        </div>

        <div className="ae-sections">
        <Block id="education" index="02" col={1} visible={isVisible('education')} order={sectionOrder('education')} title={labels.educationTitle} lead={labels.educationLead}>
          <ul className="ae-list compact ae-tl">
            {qualifications.map((q, i) => (
              <li key={`q-${i}`}>
                <span className="ae-yr">{q.year}</span>
                <div>
                  <b>{q.degree}, {q.field}</b>
                  <span className="ae-sub">{q.institution}</span>
                </div>
              </li>
            ))}
            {additionalQuals.map(q => (
              <li key={q.degree}>
                <span className="ae-yr">{q.year}</span>
                <div>
                  <b>{q.degree}</b>
                  <span className="ae-sub">{q.institution}</span>
                </div>
              </li>
            ))}
          </ul>
        </Block>

        <Block id="career" index="03" col={2} visible={isVisible('career')} order={sectionOrder('career')} title={labels.careerTitle} lead={labels.careerLead}>
          <p className="ae-subhead">{labels.academicRank}</p>
          <ul className="ae-list compact ae-tl">
            {workingExperience.map(item => (
              <li key={item.role}>
                <span className="ae-yr">{item.period}</span>
                <div>
                  <b>{item.role}</b>
                  <span className="ae-sub">{item.place}</span>
                </div>
              </li>
            ))}
          </ul>
          <p className="ae-subhead">{labels.adminResponsibilities}</p>
          <ul className="ae-list compact ae-tl">
            {adminResponsibilities.map(item => (
              <li key={item.role}>
                <span className="ae-yr">{item.period}</span>
                <div>
                  <b>{item.role}</b>
                  <span className="ae-sub">{item.place}</span>
                </div>
              </li>
            ))}
          </ul>
        </Block>

        <Block id="supervision" index="04" col={1} visible={isVisible('supervision')} order={sectionOrder('supervision')} title={labels.supervisionTitle} lead={labels.supervisionLead}>
          <p className="ae-subhead">{labels.postgraduateSupervision}</p>
          <ThesisGroups groups={postgraduateSupervision} />
          <p className="ae-subhead">{labels.internalExamination}</p>
          <ThesisGroups groups={internalExamination} />
        </Block>

        <Block id="teaching" index="05" col={2} visible={isVisible('teaching')} order={sectionOrder('teaching')} title={labels.teachingTitle} lead={labels.teachingLead}>
          <p className="ae-subhead">{labels.undergraduateCourses}</p>
                    {Array.from({ length: Math.ceil(undergraduateCourses.length / 7) || 1 }, (_, r) => (
            <ol key={r} className="ae-qual ae-qual-nodate ae-qual-c7">
              {undergraduateCourses.slice(r * 7, r * 7 + 7).map(course => (
                <li key={course}>
                  <span className="ae-qual-dot" aria-hidden="true" />
                  <b>{course}</b>
                </li>
              ))}
            </ol>
          ))}
          <p className="ae-subhead">{labels.postgraduateCourses}</p>
          <ol className={`ae-qual ae-qual-nodate ae-qual-c${postgraduateCourses.length || 1}`}>
            {postgraduateCourses.map(course => (
              <li key={course}>
                <span className="ae-qual-dot" aria-hidden="true" />
                <b>{course}</b>
              </li>
            ))}
          </ol>
          <p className="ae-subhead">{labels.associations}</p>
          <ol className={`ae-qual ae-qual-nodate ae-qual-c${associations.length || 1}`}>
            {associations.map((a, i) => (
              <li key={a.id || i}>
                <span className="ae-qual-dot" aria-hidden="true" />
                <b>{a.name}</b>
              </li>
            ))}
          </ol>
          <p className="ae-subhead">{labels.researchInterests}</p>
          <ol className={`ae-qual ae-qual-nodate ae-qual-c${researchInterests.length || 1}`}>
            {researchInterests.map(interest => (
              <li key={interest.name}>
                <span className="ae-qual-dot" aria-hidden="true" />
                <button
                  type="button"
                  aria-pressed={openInterest === interest.name}
                  onClick={() => setOpenInterest(openInterest === interest.name ? null : interest.name)}
                >
                  {interest.name}
                </button>
              </li>
            ))}
          </ol>
          {activeInterest ? (
            <motion.div className="ae-interest-panel" aria-live="polite">
              <strong>{activeInterest.name}</strong>
              <p>{activeInterest.description}</p>
            </motion.div>
          ) : (
            <motion.p className="ae-h-lead">
              {labels.selectInterest}
            </motion.p>
          )}
        </Block>

        <Block id="service" index="06" col={1} visible={isVisible('service')} order={sectionOrder('service')} title={labels.serviceTitle} lead={labels.serviceLead}>
          <p className="ae-subhead">{labels.conferences}</p>
          <ul className="ae-list compact ae-tl">
            {conferences.map((c, i) => (
              <li key={i}>
                <span className="ae-yr">Conference</span>
                <div><b>{c}</b></div>
              </li>
            ))}
          </ul>
          <p className="ae-subhead">{labels.workshops}</p>
          <ul className="ae-list compact ae-tl">
            {workshops.map((w, i) => (
              <li key={i}>
                <span className="ae-yr">Workshop</span>
                <div><b>{w}</b></div>
              </li>
            ))}
          </ul>
          <p className="ae-subhead">{labels.appointments}</p>
          {appointments.map(group => (
            <React.Fragment key={group.year}>
              <p className="ae-subhead">{group.year}</p>
              <ul className="ae-list compact ae-tl">
                {group.committees.map((committee, i) => (
                  <li key={i}>
                    <span className="ae-yr">{group.year}</span>
                    <div><b>{committee}</b></div>
                  </li>
                ))}
              </ul>
            </React.Fragment>
          ))}
        </Block>
        </div>

        <nav className="ae-index ae-mono" aria-label="About sections">
          <a href="#biography">[01] Biography</a>
          <a href="#education">[02] Education</a>
          <a href="#career">[03] Career</a>
          <a href="#supervision">[04] Supervision</a>
          <a href="#teaching">[05] Teaching &amp; Associations</a>
          <a href="#service">[06] Service &amp; Committees</a>
        </nav>
      </div>
    </div>
  );
}
