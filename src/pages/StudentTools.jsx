import React, { useEffect, useState } from 'react';
import { ExternalLink, Play, Wrench, BookOpen, Video } from 'lucide-react';
import SectionHeading from '@/components/shared/SectionHeading';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import {
  useCmsItems,
  normalizeSoftwareTool,
  normalizeCourseCode,
  normalizeTutorialVideo,
  fetchCmsCourseCodes,
  fetchCmsTutorialVideos,
  useSiteContent,
} from '@/lib/cms-client';
import {
  softwareTools as defaultSoftwareTools,
  courseCodes as defaultCourseCodes,
  tutorialVideos as defaultTutorialVideos,
} from '@/lib/publications-data';
import { DEFAULT_STUDENT_TOOLS } from '@/lib/site-content-defaults';

export default function StudentTools() {
  const { data: content } = useSiteContent('student-tools');
  const tools = useCmsItems('Software_Tools', normalizeSoftwareTool, defaultSoftwareTools);
  const [courses, setCourses] = useState(defaultCourseCodes.map(normalizeCourseCode));
  const [videos, setVideos] = useState(defaultTutorialVideos.map(normalizeTutorialVideo));

  useEffect(() => {
    let active = true;
    Promise.all([fetchCmsCourseCodes(), fetchCmsTutorialVideos()]).then(([c, v]) => {
      if (!active) return;
      if (c?.length) setCourses(c);
      if (v?.length) setVideos(v);
    });
    return () => { active = false; };
  }, []);

  const undergraduate = courses.filter(c => c.level === 'Undergraduate');
  const postgraduate = courses.filter(c => c.level === 'Postgraduate');

  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-7xl mx-auto section-px">
        <SectionHeading
          title={content.heading || DEFAULT_STUDENT_TOOLS.heading}
          subtitle={content.subtitle || DEFAULT_STUDENT_TOOLS.subtitle}
        />

        <section className="mb-14">
          <div className="flex items-center gap-3 mb-6">
            <Wrench className="w-5 h-5 text-gold" />
            <h2 className="font-heading text-xl sm:text-2xl font-bold">Course/Training Participation</h2>
          </div>
          <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
            {tools.map((tool, index) => (
              <ToolCard key={tool.id || tool.name} tool={tool} index={index} />
            ))}
          </div>
        </section>

        <section className="mb-14">
          <div className="flex items-center gap-3 mb-6">
            <BookOpen className="w-5 h-5 text-gold" />
            <h2 className="font-heading text-xl sm:text-2xl font-bold">Courses</h2>
          </div>
          <div className="grid md:grid-cols-2 gap-6">
            <CourseGroup title="Undergraduate" courses={undergraduate} />
            <CourseGroup title="Postgraduate" courses={postgraduate} />
          </div>
        </section>

        {videos.length > 0 && (
          <section>
            <div className="flex items-center gap-3 mb-6">
              <Video className="w-5 h-5 text-gold" />
              <h2 className="font-heading text-xl sm:text-2xl font-bold">Tutorial Videos</h2>
            </div>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {videos.map(video => (
                <a
                  key={video.id || video.title}
                  href={video.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="card-clean p-5 flex items-start gap-3 hover-lift group"
                >
                  <span className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center shrink-0">
                    <Play className="w-4 h-4 text-gold" />
                  </span>
                  <span className="flex-1 min-w-0">
                    <span className="font-medium text-sm group-hover:text-gold transition-colors block">{video.title}</span>
                  </span>
                  {video.url && <ExternalLink className="w-4 h-4 text-muted-foreground shrink-0" />}
                </a>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

function CourseGroup({ title, courses }) {
  if (!courses.length) return null;
  return (
    <div className="bg-card border border-border rounded-xl p-5 sm:p-6">
      <h3 className="font-heading text-lg font-semibold text-gold mb-4">{title}</h3>
      <ul className="space-y-3">
        {courses.map(course => (
          <li key={course.id || course.code} className="flex items-start gap-3 text-sm">
            <span className="font-mono text-xs font-semibold text-gold bg-gold/10 rounded px-2 py-1 shrink-0">{course.code}</span>
            <span className="text-foreground/90 flex-1">
              {course.url ? (
                <a href={course.url} target="_blank" rel="noopener noreferrer" className="hover:text-gold hover:underline inline-flex items-center gap-1">
                  {course.title} <ExternalLink className="w-3.5 h-3.5" />
                </a>
              ) : course.title}
            </span>
            {!course.active && <span className="text-xs text-muted-foreground">(inactive)</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}

function ToolCard({ tool, index }) {
  const { ref, isVisible } = useScrollReveal(0.1, index * 80);
  return (
    <div
      ref={ref}
      className={`card-clean p-6 flex flex-col hover-lift ${isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-6'} transition-all duration-700`}
    >
      <h3 className="text-display-sm font-semibold mb-2">{tool.name}</h3>
      {tool.description && <p className="text-sm text-muted-foreground mb-4">{tool.description}</p>}
      {tool.features?.length > 0 && (
        <ul className="space-y-1.5 mb-5">
          {tool.features.map((f, i) => (
            <li key={i} className="flex items-start gap-2 text-xs text-muted-foreground">
              <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-gold shrink-0" />
              <span>{f}</span>
            </li>
          ))}
        </ul>
      )}
      <div className="mt-auto pt-4 border-t border-border flex flex-wrap items-center gap-3">
        {tool.videoUrl && (
          <a href={tool.videoUrl} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 text-sm font-medium text-gold hover:underline">
            <Play className="w-4 h-4" /> Video / Demo
          </a>
        )}
        {tool.url && (
          <a href={tool.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 text-sm font-medium text-gold hover:underline">
            Open tool <ExternalLink className="w-4 h-4" />
          </a>
        )}
        {!tool.url && !tool.videoUrl && <span className="text-xs text-muted-foreground">Link coming soon</span>}
      </div>
    </div>
  );
}
