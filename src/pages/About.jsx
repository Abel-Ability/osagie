import React, { useState } from 'react';
import { Link } from 'react-router-dom';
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
  ADDITIONAL_QUALIFICATIONS,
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

function Block({ id, index, title, lead, children }) {
  return (
    <section className="ae-block" id={id}>
      <div className="ae-h">
        <span className="ae-mono ae-label">{index}</span>
        <h2 className="ae-h2">{title}</h2>
        {lead && <p className="ae-h-lead">{lead}</p>}
      </div>
      <div>{children}</div>
    </section>
  );
}

function ThesisGroups({ groups }) {
  return groups.map(group => (
    <React.Fragment key={group.session}>
      <p className="ae-subhead">{group.session}</p>
      <ul className="ae-list">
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
  ));
}

export default function About() {
  const [openInterest, setOpenInterest] = useState(null);
  const { data: aboutContent } = useSiteContent('about', '');
  const qualifications = useCmsItems('About_Qualifications', normalizeQualification, DEFAULT_QUALIFICATIONS);
  const associations = useCmsItems('About_Associations', normalizeAssociation, DEFAULT_ASSOCIATIONS);
  const researchInterests = useCmsItems('About_Interests', normalizeInterest, DEFAULT_INTERESTS);
  const publications = useCmsItems('Publications', item => item, []);

  const bioPara1 = aboutContent.biographyParagraph1 || DEFAULT_ABOUT.biographyParagraph1;
  const bioPara2 = aboutContent.biographyParagraph2 || DEFAULT_ABOUT.biographyParagraph2;
  const teachingYears = aboutContent.teachingYears || DEFAULT_ABOUT.teachingYears;
  const pubCount = publications.length || 32;
  const thesesCount = POSTGRADUATE_SUPERVISION.reduce((n, g) => n + g.theses.length, 0)
    + INTERNAL_EXAMINATION.reduce((n, g) => n + g.theses.length, 0);
  const activeInterest = researchInterests.find(i => i.name === openInterest);

  return (
    <div className="ae-page">
      <header className="ae-hero">
        <img className="ae-hero-bg" src={assetUrl('/services/geophysical-surveys.jpg')} alt="" aria-hidden="true" />
        <div className="ae-hero-shade" aria-hidden="true" />
        <div className="ae-hero-inner">
          <div className="ae-crumbs ae-mono">
            <Link to="/">Home</Link>
            <span>/</span>
            <span aria-current="page">About</span>
            <span className="ae-idx ae-label">01</span>
          </div>

          <div className="ae-hero-main">
            <h1 className="ae-h1">Abel U. Osagie</h1>
            <div className="ae-hero-side">
              <p className="ae-hero-role ae-mono">Dr. Abel Uyimwen Osagie</p>
              <p className="ae-hero-lead">Associate Professor of Geophysics, University of Abuja, Nigeria.</p>
              <Link to="/publications" className="ae-btn dark">Read the work <span>↘</span></Link>
            </div>
          </div>

          <div className="ae-facts" style={{ '--ae-n': 4 }}>
            <Link to="/publications" className="ae-fact">
              <span className="ae-fact-k ae-mono">Publications</span>
              <span className="ae-fact-num">{pubCount}</span>
              <span className="ae-fact-txt">Papers &amp; chapter</span>
              <span className="ae-arr">↘</span>
            </Link>
            <div className="ae-fact">
              <span className="ae-fact-k ae-mono">Years teaching</span>
              <span className="ae-fact-num">{teachingYears}</span>
              <span className="ae-fact-txt">University of Abuja</span>
              <span className="ae-fact-note">Graduate Assistant to Associate Professor</span>
            </div>
            <div className="ae-fact">
              <span className="ae-fact-k ae-mono">Theses</span>
              <span className="ae-fact-num">{String(thesesCount).padStart(2, '0')}</span>
              <span className="ae-fact-txt">Supervised &amp; examined</span>
              <span className="ae-fact-note">PhD and MSc</span>
            </div>
            <a href="#education" className="ae-fact">
              <span className="ae-fact-k ae-mono">Education</span>
              <span className="ae-fact-num">05</span>
              <span className="ae-fact-txt">Degrees &amp; certificates</span>
              <span className="ae-arr">↘</span>
            </a>
          </div>
        </div>
      </header>

      <div className="ae-body">
        <section className="ae-intro" id="biography">
          <figure className="ae-portrait">
            <img src={portrait} alt="Dr. Abel Uyimwen Osagie" />
            <figcaption className="ae-mono">Associate Professor of Geophysics · University of Abuja</figcaption>
          </figure>
          <div className="ae-text">
            <p className="ae-big">Geophysicist, educator and university leader.</p>
            <div className="ae-prose">
              {ABOUT_INTRO_PARAGRAPHS.map((text, i) => <p key={i}>{text}</p>)}
              <p dangerouslySetInnerHTML={{ __html: bioPara1 }} />
              <p dangerouslySetInnerHTML={{ __html: bioPara2 }} />
            </div>
            <div className="ae-ctas">
              <Link to="/publications" className="ae-btn">Read his work <span>↘</span></Link>
              <Link to="/contact" className="ae-btn">Get in touch <span>↘</span></Link>
            </div>
          </div>
        </section>

        <div className="ae-gallery">
          <figure className="wide">
            <img src={assetUrl('/services/geophysical-surveys.jpg')} alt="Geophysical field surveys" />
            <figcaption className="ae-mono">[01] Geophysical field surveys and subsurface investigation</figcaption>
          </figure>
          <figure className="tall">
            <img src={assetUrl('/services/gis-mapping.jpg')} alt="GIS and spatial mapping" />
            <figcaption className="ae-mono">[02] GIS, remote sensing and spatial analysis</figcaption>
          </figure>
        </div>

        <Block id="education" index="02" title="Education" lead="Degrees and certificates from Benin City, Abuja, South Korea and Malaysia.">
          <ul className="ae-list">
            {qualifications.map((q, i) => (
              <li key={`q-${i}`}>
                <span className="ae-yr">{q.year}</span>
                <div>
                  <b>{q.degree}, {q.field}</b>
                  <span className="ae-sub">{q.institution}</span>
                </div>
              </li>
            ))}
            {ADDITIONAL_QUALIFICATIONS.map(q => (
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

        <Block id="career" index="03" title="Career" lead="Teaching, leadership and service at the University of Abuja.">
          <p className="ae-subhead">Academic rank</p>
          <ul className="ae-list">
            {WORKING_EXPERIENCE.map(item => (
              <li key={item.role}>
                <span className="ae-yr">{item.period}</span>
                <div>
                  <b>{item.role}</b>
                  <span className="ae-sub">{item.place}</span>
                </div>
              </li>
            ))}
          </ul>
          <p className="ae-subhead">Administrative responsibilities</p>
          <ul className="ae-list compact">
            {ADMINISTRATIVE_RESPONSIBILITIES.map(item => (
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

        <Block id="supervision" index="04" title="Supervision & Examination" lead="Postgraduate theses supervised and examined.">
          <p className="ae-subhead">Postgraduate supervision</p>
          <ThesisGroups groups={POSTGRADUATE_SUPERVISION} />
          <p className="ae-subhead">Internal examination</p>
          <ThesisGroups groups={INTERNAL_EXAMINATION} />
        </Block>

        <Block id="teaching" index="05" title="Teaching & Associations" lead="Courses taught, professional membership and research interests.">
          <p className="ae-subhead">Undergraduate courses</p>
          <ul className="ae-pills">
            {COURSES_UNDERGRADUATE.map(course => <li key={course}>{course}</li>)}
          </ul>
          <p className="ae-subhead">Postgraduate courses</p>
          <ul className="ae-pills">
            {COURSES_POSTGRADUATE.map(course => <li key={course}>{course}</li>)}
          </ul>
          <p className="ae-subhead">Professional associations</p>
          <ul className="ae-list compact">
            {associations.map((a, i) => (
              <li key={a.id || i}>
                <span className="ae-yr">Member</span>
                <div><b>{a.name}</b></div>
              </li>
            ))}
          </ul>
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
            <div className="ae-interest-panel" aria-live="polite">
              <strong>{activeInterest.name}</strong>
              <p>{activeInterest.description}</p>
            </div>
          ) : (
            <p className="ae-h-lead">Select an interest above to read more.</p>
          )}
        </Block>

        <Block id="service" index="06" title="Service & Committees" lead="Book chapters, conferences, workshops and university appointments.">
          <p className="ae-subhead">Contribution to books</p>
          <ul className="ae-list compact">
            {BOOK_CHAPTERS.map(ch => (
              <li key={ch.title}>
                <span className="ae-yr">{ch.year}</span>
                <div>
                  <b>{ch.title}</b>
                  <span className="ae-sub">{ch.authors}</span>
                  <span className="ae-sub"><em>In {ch.book}</em> ({ch.pages}), {ch.publisher}</span>
                </div>
              </li>
            ))}
          </ul>
          <p className="ae-subhead">Conferences organised / attended</p>
          <ul className="ae-list compact">
            {CONFERENCES.map((c, i) => (
              <li key={i}>
                <span className="ae-yr">Conference</span>
                <div><b>{c}</b></div>
              </li>
            ))}
          </ul>
          <p className="ae-subhead">Workshops</p>
          <ul className="ae-list compact">
            {WORKSHOPS.map((w, i) => (
              <li key={i}>
                <span className="ae-yr">Workshop</span>
                <div><b>{w}</b></div>
              </li>
            ))}
          </ul>
          <p className="ae-subhead">Community service — appointments</p>
          {APPOINTMENTS.map(group => (
            <React.Fragment key={group.year}>
              <p className="ae-subhead">{group.year}</p>
              <ul className="ae-list compact">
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
