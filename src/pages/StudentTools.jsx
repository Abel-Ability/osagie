import React, { useEffect, useState } from 'react';
import { ExternalLink, Play, Wrench, BookOpen, Video, X, Loader2 } from 'lucide-react';
import SectionHeading from '@/components/shared/SectionHeading';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import {
  useCmsItems,
  normalizeSoftwareTool,
  normalizeCourseCode,
  normalizeTutorialVideo,
  fetchCmsCourseCodes,
  fetchCmsTutorialVideos,
  courseLevelFromCode,
  useSiteContent,
} from '@/lib/cms-client';
import {
  softwareTools as defaultSoftwareTools,
  courseCodes as defaultCourseCodes,
  tutorialVideos as defaultTutorialVideos,
} from '@/lib/publications-data';
import { DEFAULT_STUDENT_TOOLS } from '@/lib/site-content-defaults';
import Sections, { Section } from '@/components/layout/Sections';

const EMBED_HEIGHT = 'clamp(420px, 72vh, 820px)';

function AppToolCard({ tool, index }) {
  const { ref, isVisible } = useScrollReveal(0.1, index * 100);
  const [showEmbed, setShowEmbed] = useState(false);
  const [embedLoading, setEmbedLoading] = useState(true);
  const embedUrl = tool.url || tool.videoUrl;

  return (
    <article
      ref={ref}
      className={`bg-card border border-border rounded-xl p-6 sm:p-7 flex flex-col transition-all duration-700 hover:border-gold/40 hover:shadow-md ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      }`}
    >
      <h2 className="text-display-sm font-bold mb-2 flex items-center gap-2">
        <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-gold text-navy text-lg font-bold">
          {index + 1}
        </span>
        {tool.name.replace(/\(Undergraduate\)/g, '(UG)').replace(/\(Postgraduate\)/g, '(PG)')}
      </h2>
      {tool.description && (
        <p className="text-sm sm:text-base text-foreground/90 mb-4">{tool.description}</p>
      )}
      {tool.features?.length > 0 && (
        <ul className="mt-4 space-y-2 mb-6">
          {tool.features.map((feature, i) => (
            <li key={i} className="flex items-start gap-2 text-sm text-muted-foreground">
              <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-gold shrink-0" />
              <span>{feature}</span>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-auto pt-4 border-t border-border">
        {embedUrl ? (
          <div className="flex flex-wrap items-center gap-3 mb-4">
            <button
              type="button"
              onClick={() => {
                setShowEmbed((v) => !v);
                setEmbedLoading(true);
              }}
              className="inline-flex items-center gap-2 px-4 py-2.5 bg-gold text-white dark:text-navy font-semibold rounded-md hover:bg-gold/90 transition-colors text-sm"
            >
              {showEmbed ? <X className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              {showEmbed ? 'Close form' : 'Load form'}
            </button>
          </div>
        ) : (
          <span className="inline-flex items-center gap-2 px-4 py-2.5 border border-border text-muted-foreground rounded-md text-sm">
            Embed link coming soon
          </span>
        )}

        {showEmbed && embedUrl && (
          <div className="mt-5 rounded-xl border border-border overflow-hidden bg-background">
            <div
              className="relative w-full overflow-hidden"
              style={{ height: EMBED_HEIGHT, minHeight: '450px' }}
            >
              {embedLoading && (
                <div className="absolute inset-0 z-10 flex flex-col items-center justify-center gap-2 bg-card/95 text-muted-foreground text-sm pointer-events-none">
                  <Loader2 className="w-6 h-6 text-gold animate-spin" />
                  <span>Loading tool...</span>
                </div>
              )}
              <iframe
                src={embedUrl}
                title={tool.name}
                className="border-0 absolute top-0 left-0 origin-top-left"
                style={{ width: '100%', height: '100%' }}
                loading="lazy"
                onLoad={() => setEmbedLoading(false)}
                onError={() => setEmbedLoading(false)}
              />
            </div>
          </div>
        )}
      </div>
    </article>
  );
}

const DRIVE_ID = /(?:\/file\/d\/|[?&]id=)([-\w]{10,})/;

function getDriveFileId(url = '') {
  const match = String(url).match(DRIVE_ID);
  return match ? match[1] : '';
}

function toDrivePreviewUrl(url = '') {
  const id = getDriveFileId(url);
  return id ? `https://drive.google.com/file/d/${id}/preview` : url;
}

function toDrivePosterUrl(url = '') {
  const id = getDriveFileId(url);
  return id ? `https://drive.google.com/thumbnail?id=${id}&sz=w800` : '';
}

function VideoCard({ video, index, isPlaying, onToggle }) {
  const { ref, isVisible } = useScrollReveal(0.1, index * 100);
  const cardRef = React.useRef(null);
  const canPlay = Boolean(video.url);
  const poster = toDrivePosterUrl(video.url);
  // The link is the same in the local list and the sheet, so the open card
  // stays open when the sheet rows arrive.
  const videoKey = video.url || video.id || video.title;

  // Open in place, then bring the card to the top so the page does not jump.
  const open = () => {
    onToggle(isPlaying ? null : videoKey);
    requestAnimationFrame(() => {
      cardRef.current?.scrollIntoView({ block: 'start', behavior: 'smooth' });
    });
  };

  return (
    <article
      ref={(node) => {
        ref.current = node;
        cardRef.current = node;
      }}
      className={`card-clean flex flex-col items-center gap-2 rounded-xl transition-all duration-500 scroll-mt-20 ${isPlaying ? 'p-2 sm:p-5 sm:col-span-2' : 'p-3 sm:p-5 sm:hover-lift'} ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-4'}`}
    >
      {isPlaying && canPlay ? (
        <>
          <h3 className="sm:hidden text-sm font-semibold text-center line-clamp-2 px-1">{video.title}</h3>
          <div className="relative w-full aspect-video rounded-lg overflow-hidden bg-black">
            <iframe
              src={toDrivePreviewUrl(video.url)}
              title={video.title}
              className="absolute inset-0 w-full h-full border-0"
              allow="autoplay; fullscreen; encrypted-media; picture-in-picture"
              allowFullScreen
            />
            <button
              type="button"
              onClick={() => onToggle(null)}
              aria-label={`Close ${video.title}`}
              title="Close video"
              className="absolute top-1 right-1 z-10 p-2.5 sm:p-1.5 rounded-full bg-black/70 text-white hover:bg-black/90 transition-colors"
            >
              <X className="w-6 h-6 sm:w-4 sm:h-4" />
            </button>
          </div>
          <h3 className="hidden sm:block text-sm sm:text-base font-semibold text-center line-clamp-2">{video.title}</h3>
        </>
      ) : (
        <>
          <button
            type="button"
            onClick={() => (canPlay ? open() : null)}
            disabled={!canPlay}
            className="relative w-full aspect-video rounded-lg bg-muted overflow-hidden group disabled:cursor-not-allowed"
            aria-label={canPlay ? `Play ${video.title}` : `${video.title} has no video link`}
          >
            {poster && (
              <img
                src={poster}
                alt=""
                aria-hidden="true"
                loading="lazy"
                className="absolute inset-0 w-full h-full object-cover opacity-80 group-hover:opacity-100 transition-opacity"
              />
            )}
            <span className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 flex items-center justify-center w-14 h-14 sm:w-12 sm:h-12 rounded-full bg-black/55 text-white backdrop-blur-sm group-hover:bg-black/70 transition-colors">
              <Play className="w-7 h-7 sm:w-6 sm:h-6 translate-x-0.5" fill="currentColor" />
            </span>
          </button>
          <h3 className="text-sm sm:text-base font-semibold text-center line-clamp-2">{video.title}</h3>
        </>
      )}
    </article>
  );
}

export default function StudentTools() {
  const { data: content } = useSiteContent('student-tools');
  const tools = useCmsItems('Course_Participation', normalizeSoftwareTool, defaultSoftwareTools);
  const [courses, setCourses] = useState(defaultCourseCodes.map(normalizeCourseCode));
  const [videos, setVideos] = useState(defaultTutorialVideos.map(normalizeTutorialVideo));
  const [playingVideoId, setPlayingVideoId] = useState(null);

  useEffect(() => {
    let active = true;
    Promise.all([fetchCmsCourseCodes(), fetchCmsTutorialVideos()]).then(([c, v]) => {
      if (!active) return;
      if (c?.length) setCourses(c);
      if (v?.length) setVideos(v);
    });
    return () => { active = false; };
  }, []);

  const levelOrder = ['Undergraduate', 'Postgraduate', 'Professional'];
  const groupedCourses = courses.reduce((acc, course) => {
    const level = course.level || courseLevelFromCode(course.code);
    if (!acc[level]) acc[level] = [];
    acc[level].push(course);
    return acc;
  }, {});
  Object.keys(groupedCourses).forEach(level => {
    groupedCourses[level].sort((a, b) => String(a.code || '').localeCompare(String(b.code || '')));
  });
  const levels = Object.keys(groupedCourses).sort((a, b) => {
    const ai = levelOrder.indexOf(a);
    const bi = levelOrder.indexOf(b);
    if (ai >= 0 && bi >= 0) return ai - bi;
    if (ai >= 0) return -1;
    if (bi >= 0) return 1;
    return 0;
  });

  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-7xl mx-auto section-px">
        <Sections page="student-tools">
        <Section id="header">
        <SectionHeading
          title={content.heading || DEFAULT_STUDENT_TOOLS.heading}
          subtitle={content.subtitle || DEFAULT_STUDENT_TOOLS.subtitle}
        />
        </Section>

        {/* Course/Training Participation (software tools) */}
        <Section id="tools">
        <section className="mb-14">
          <div className="flex items-center gap-3 mb-6">
            <Wrench className="w-5 h-5 text-gold" />
            <h2 className="font-heading text-xl sm:text-2xl font-bold">Course/Training Participation</h2>
          </div>
          <div className="grid gap-6">
            {tools.map((tool, index) => (
              <AppToolCard key={tool.id || tool.name} tool={tool} index={index} />
            ))}
          </div>
        </section>

        </Section>

        {/* Courses */}
        <Section id="courses">
        <section className="mb-14">
          <div className="flex items-center gap-3 mb-6">
            <BookOpen className="w-5 h-5 text-gold" />
            <h2 className="font-heading text-xl sm:text-2xl font-bold">Courses</h2>
          </div>
          <div className="grid md:grid-cols-2 gap-6">
            {levels.map(level => (
              <CourseGroup key={level} title={level} courses={groupedCourses[level]} />
            ))}
            {levels.length % 2 === 1 && (
              <div className="bg-card/50 border border-dashed border-border rounded-xl p-5 sm:p-6 flex items-center justify-center min-h-[160px]">
                <p className="text-sm text-muted-foreground text-center">More course categories coming soon</p>
              </div>
            )}
          </div>
        </section>

        </Section>

        {/* Tutorial Videos */}
        <Section id="videos">
        {videos.length > 0 && (
          <section>
            <div className="flex items-center gap-3 mb-6">
              <Video className="w-5 h-5 text-gold" />
              <h2 className="font-heading text-xl sm:text-2xl font-bold">Tutorial Videos</h2>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 sm:gap-5">
              {videos.map((video, index) => {
                const videoId = video.url || video.id || video.title;
                return (
                  <VideoCard
                    key={videoId}
                    video={video}
                    index={index}
                    isPlaying={playingVideoId === videoId}
                    onToggle={setPlayingVideoId}
                  />
                );
              })}
            </div>
          </section>
        )}
        </Section>
        </Sections>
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
        {courses.map(course => {
          const inactive = !course.active;
          return (
            <li key={course.id || course.code} className={`flex items-start gap-3 text-sm ${inactive ? 'opacity-50' : ''}`}>
              <span className={`font-mono text-xs font-semibold rounded px-2 py-1 shrink-0 ${
                inactive ? 'bg-muted text-muted-foreground' : 'text-gold bg-gold/10'
              }`}>{course.code}</span>
              <span className={`flex-1 ${inactive ? 'text-muted-foreground' : 'text-foreground/90'}`}>
                {!inactive && course.url ? (
                  <a href={course.url} target="_blank" rel="noopener noreferrer" className="hover:text-gold hover:underline inline-flex items-center gap-1">
                    {course.title} <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                ) : course.title}
              </span>
              {inactive && <span className="text-xs text-muted-foreground">(inactive)</span>}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
