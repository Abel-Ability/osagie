import React, { useState } from 'react';
import { GraduationCap, Award, BookOpen, Users } from 'lucide-react';
import SectionHeading from '@/components/shared/SectionHeading';
import AcademicProfileLinks from '@/components/shared/AcademicProfileLinks';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import { useSiteContent, useCmsItems, normalizeQualification, normalizeInterest, normalizeAssociation } from '@/lib/cms-client';
import {
  DEFAULT_ABOUT,
  DEFAULT_QUALIFICATIONS,
  DEFAULT_ASSOCIATIONS,
  DEFAULT_INTERESTS,
} from '@/lib/site-content-defaults';

function RevealDiv({ children, className = "", delay = 0 }) {
  const { ref, isVisible } = useScrollReveal();
  return (
    <div
      ref={ref}
      className={`transition-all duration-700 ${isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'} ${className}`}
      style={{ transitionDelay: `${delay}ms` }}>
      {children}
    </div>
  );
}

export default function About() {
  const [openInterest, setOpenInterest] = useState(null);
  const { data: aboutContent } = useSiteContent('about', '');
  const qualifications = useCmsItems('About_Qualifications', normalizeQualification, DEFAULT_QUALIFICATIONS);
  const associations = useCmsItems('About_Associations', normalizeAssociation, DEFAULT_ASSOCIATIONS);
  const researchInterests = useCmsItems('About_Interests', normalizeInterest, DEFAULT_INTERESTS);

  const bioPara1 = aboutContent.biographyParagraph1 || DEFAULT_ABOUT.biographyParagraph1;
  const bioPara2 = aboutContent.biographyParagraph2 || DEFAULT_ABOUT.biographyParagraph2;
  const teachingYears = aboutContent.teachingYears || DEFAULT_ABOUT.teachingYears;
  const teachingDescription = aboutContent.teachingDescription || DEFAULT_ABOUT.teachingDescription;

  return (
    <div className="py-12 sm:py-20 px-4">
      <div className="max-w-5xl mx-auto">
        <SectionHeading title="About Me" subtitle="Academic background, research interests, and professional journey" />

        {/* Biography */}
        <RevealDiv className="mb-16">
          <div className="bg-card border border-border rounded-2xl p-6 sm:p-10 space-y-5">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center">
                <BookOpen className="w-5 h-5 text-gold" />
              </div>
              <h3 className="font-heading text-xl font-semibold">Biography</h3>
            </div>
            <p className="text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: bioPara1 }} />
            <p className="text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: bioPara2 }} />
          </div>
        </RevealDiv>

        {/* Academic Qualifications */}
        <RevealDiv className="mb-16" delay={100}>
          <div className="bg-card border border-border rounded-2xl p-6 sm:p-10">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center">
                <GraduationCap className="w-5 h-5 text-gold" />
              </div>
              <h3 className="font-heading text-xl font-semibold">Academic Qualifications</h3>
            </div>
            <div className="space-y-4">
              {qualifications.map((q, i) => (
                <div key={i} className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-6 p-4 rounded-lg bg-muted/50 border border-border/50">
                  <span className="font-heading font-bold text-gold text-lg w-16 shrink-0">{q.degree}</span>
                  <div className="flex-1">
                    <p className="font-medium">{q.field}</p>
                    <p className="text-sm text-muted-foreground">{q.institution}</p>
                  </div>
                  <span className="text-sm font-mono text-muted-foreground">{q.year}</span>
                </div>
              ))}
            </div>
          </div>
        </RevealDiv>

        {/* Teaching Experience */}
        <RevealDiv className="mb-16" delay={150}>
          <div className="bg-card border border-border rounded-2xl p-6 sm:p-10">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center">
                <Users className="w-5 h-5 text-gold" />
              </div>
              <h3 className="font-heading text-xl font-semibold">Teaching Experience</h3>
            </div>
            <div className="flex items-center gap-4 mb-3">
              <span className="font-heading text-4xl font-bold text-gold">{teachingYears}</span>
              <span className="text-lg font-medium">Years of University-Level Teaching</span>
            </div>
            <p className="text-muted-foreground">{teachingDescription}</p>
          </div>
        </RevealDiv>

        {/* Professional Associations */}
        <RevealDiv className="mb-16" delay={200}>
          <div className="bg-card border border-border rounded-2xl p-6 sm:p-10">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center">
                <Award className="w-5 h-5 text-gold" />
              </div>
              <h3 className="font-heading text-xl font-semibold">Professional Associations</h3>
            </div>
            <ul className="space-y-3">
              {associations.map((a, i) => (
                <li key={a.id || i} className="flex items-center gap-3">
                  <span className="w-2 h-2 rounded-full bg-gold shrink-0" />
                  <span>{a.name}</span>
                </li>
              ))}
            </ul>
          </div>
        </RevealDiv>

        {/* Research Interests */}
        <RevealDiv className="mb-16" delay={250}>
          <div className="bg-card border border-border rounded-2xl p-6 sm:p-10">
            <h3 className="font-heading text-xl font-semibold mb-6">Research Interests</h3>
            <div className="flex flex-wrap gap-2 mb-6">
              {researchInterests.map((interest) => {
                const isOpen = openInterest === interest.name;
                return (
                  <button
                    type="button"
                    key={interest.name}
                    onClick={() => setOpenInterest(isOpen ? null : interest.name)}
                    aria-expanded={isOpen}
                    className={`px-4 py-2 rounded-full text-sm font-medium transition-colors cursor-pointer ${isOpen
                      ? 'bg-gold text-card border border-gold'
                      : 'bg-gold/10 text-gold border border-gold/20 hover:bg-gold/20'}`}>
                    {interest.name}
                  </button>
                );
              })}
            </div>
            <div aria-live="polite">
              {openInterest
                ? (() => {
                    const active = researchInterests.find((i) => i.name === openInterest);
                    return (
                      <div className="p-4 rounded-xl border border-border/50 bg-muted/50">
                        <span className="block font-heading text-sm font-semibold text-gold uppercase tracking-wide mb-2">{active.name}</span>
                        <span className="block text-sm text-muted-foreground leading-relaxed">{active.description}</span>
                      </div>
                    );
                  })()
                : (
                  <p className="text-sm text-muted-foreground">Click on an interest above to view its description.</p>
                )}
            </div>
          </div>
        </RevealDiv>

        {/* Academic Profiles */}
        <RevealDiv delay={300}>
          <div className="bg-card border border-border rounded-2xl p-6 sm:p-10">
            <h3 className="font-heading text-xl font-semibold mb-6">Academic Profiles</h3>
            <AcademicProfileLinks />
          </div>
        </RevealDiv>
      </div>
    </div>
  );
}
