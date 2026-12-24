import React, { useState, useRef, useEffect } from 'react';
import { softwareTools, courseCodes, tutorialVideos } from '@/lib/publications-data';
import { fetchCmsSoftwareTools, fetchCmsCourseCodes, fetchCmsTutorialVideos, useSiteContent } from '@/lib/cms-client';
import { DEFAULT_SOFTWARE_TEXT } from '@/lib/site-content-defaults';
import { Play, Monitor, X, Loader2, ExternalLink } from 'lucide-react';
import SectionHeading from '@/components/shared/SectionHeading';
import { useScrollReveal } from '@/hooks/useScrollReveal';

const GAS_URLS = {
  "Course Participation (UG)": "https://script.google.com/macros/s/AKfycbxrPdXaFH0nGy_tlaT3cNvfCGSSuninq6Gs1-nJpzwvDd-Xz3ov291gsDwIW4IPGev3/exec?embed=true",
  "Course Participation (PG)": "https://script.google.com/macros/s/AKfycbwqdPCES14oSLRDd-XqleLpQ8r-NQQr2JksOYOzuQo0V1mFUcVMxLIeE0C5D0Y6kuCW/exec?embed=true",
  "Course Participation (GDS)": "https://script.google.com/macros/s/AKfycbzyZE6InQRV6yDKnW1s70qjoNR6RiY3I13oqca1Q9qXqSTqZEgcWxDJ7jdN_rV-SRvt/exec?embed=true",
  "Assignment Submission (UG)": "https://script.google.com/macros/s/AKfycbyNhquGrT-HyWlcYsLcTIXFcg-5bdXndu9ALotO06fvVx2BTz1oAXzcM4Rs-DFhbW72Qg/exec?embed=true",
  "Assignment Submission (PG)": "https://script.google.com/macros/s/AKfycbx52mXfYz6SMVqnGqWBeyooC_fuPShLO-BPD4dJsCjKnpQ94bj-x-4P9LWcyuzHwgsflw/exec?embed=true",
  "FYP Submission": "https://script.google.com/macros/s/AKfycbz1i45u4lPgEdOOI_hZPMKzYQ63Lqs2Vyx4fP1-9h3_YMEkGJOlQXRrvY3gsxtrDPhP/exec?embed=true",
  "Pre-Workshop Assessment (Canvas)": "https://script.google.com/macros/s/AKfycbwhacsOtW7nu1M9HZ0sthQfjRlmSvgR6ZwfVrPAUmKuknhixnkSMpHYWocNQWEpExix/exec?embed=true",
  "Post-Workshop Assessment (Canvas)": "https://script.google.com/macros/s/AKfycbyCU7N9Pqd5NvMDopiQeTBApWzUoV11fxm7N0w83LLXXy1HDMezgDyLkXu9u3Oip5zR/exec?embed=true",
};

const FEATURED_TOOLS = [
  "FYP Submission",
  "Course Participation (UG)",
  "Course Participation (PG)",
  "Course Participation (GDS)",
  "Assignment Submission (UG)",
  "Assignment Submission (PG)",
];

function driveEmbedUrl(url) {
  const match = url.match(/\/file\/d\/([^/]+)/);
  return match ? `https://drive.google.com/file/d/${match[1]}/preview` : url;
}

const COURSE_LEVEL_GROUPS = ["Undergraduate", "Postgraduate"];

function courseGroup(level) {
  return String(level || '').toLowerCase().startsWith('under') ? "Undergraduate" : "Postgraduate";
}

function CourseCodeButton({ course }) {
  const hasUrl = /^https?:\/\//i.test(course.url || '');
  const content = (
    <>
      <span className="inline-flex items-center gap-1.5 font-heading font-bold text-sm text-gold">
        {course.code}
        {hasUrl && <ExternalLink className="w-3.5 h-3.5" />}
      </span>
      <span className="text-xs sm:text-sm text-muted-foreground leading-snug">{course.title}</span>
      {!hasUrl && (
        <span className="text-[10px] uppercase tracking-wide text-muted-foreground/80">Under development</span>
      )}
    </>
  );
  if (hasUrl) {
    return (
      <a
        href={course.url}
        target="_blank"
        rel="noopener noreferrer"
        title={`Open ${course.code} on CanvasLite`}
        className="flex flex-col gap-1.5 bg-card border border-border rounded-xl px-4 py-3.5 hover:border-gold/60 hover:shadow-md transition-all"
      >
        {content}
      </a>
    );
  }
  return (
    <div
      aria-disabled="true"
      className="flex flex-col gap-1.5 bg-card/60 border border-border/60 rounded-xl px-4 py-3.5 opacity-70 cursor-not-allowed"
    >
      {content}
    </div>
  );
}

function FeaturedToolCard({ tool, onSelect, onPlayVideo }) {
  const { ref, isVisible } = useScrollReveal();
  return (
    <div
      ref={ref}
      onClick={() => onSelect(tool)}
      className={`bg-card border border-border rounded-xl p-6 hover:border-gold/40 hover:shadow-lg transition-all duration-500 cursor-pointer flex flex-col ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      }`}
    >
      <div className="flex-1">
        <h3 className="font-heading font-semibold text-xl mb-2">{tool.name}</h3>
        <p className="text-sm text-muted-foreground">{tool.description}</p>
      </div>
      {tool.videoUrl && (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onPlayVideo({ title: tool.name, url: tool.videoUrl });
          }}
          aria-label={`Play ${tool.name} tutorial video`}
          title={`Play ${tool.name} tutorial video`}
          className="mt-4 w-full h-11 rounded-lg bg-gradient-to-br from-red-500/10 to-red-500/5 hover:from-red-500/20 hover:to-red-500/10 flex items-center justify-center border border-border/50 hover:border-red-500/40 transition-colors"
        >
          <Play className="w-5 h-5 text-red-500" />
        </button>
      )}
    </div>
  );
}

function VideoCard({ video, onSelect }) {
  const { ref, isVisible } = useScrollReveal();
  return (
    <div
      ref={ref}
      onClick={() => onSelect(video)}
      className={`bg-card border border-border rounded-xl p-3.5 sm:p-5 hover:border-gold/40 transition-all duration-500 cursor-pointer ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      }`}
    >
      <div className="w-full h-20 sm:h-24 rounded-lg bg-gradient-to-br from-red-500/10 to-red-500/5 flex items-center justify-center mb-3 sm:mb-4 border border-border/50">
        <Play className="w-7 h-7 sm:w-8 sm:h-8 text-red-500" />
      </div>
      <h4 className="font-semibold text-xs sm:text-sm leading-snug">{video.title}</h4>
    </div>
  );
}

export default function Software() {
  const [activeTool, setActiveTool] = useState(null);
  const [activeVideo, setActiveVideo] = useState(null);
  const [toolLoading, setToolLoading] = useState(true);
  const [videoLoading, setVideoLoading] = useState(true);
  const [cmsTools, setCmsTools] = useState(softwareTools);
  const [cmsCourseCodes, setCmsCourseCodes] = useState(courseCodes);
  const [cmsVideos, setCmsVideos] = useState(tutorialVideos);
  const [toolsLoaded, setToolsLoaded] = useState(false);
  const [videosLoaded, setVideosLoaded] = useState(false);
  const toolIframeRef = useRef(null);
  const videoIframeRef = useRef(null);
  const { data: pageContent } = useSiteContent('software');
  const moodleUrl = pageContent.moodleUrl || DEFAULT_SOFTWARE_TEXT.moodleUrl;
  const moodleLabel = pageContent.moodleButtonLabel || DEFAULT_SOFTWARE_TEXT.moodleButtonLabel;

  useEffect(() => {
    let active = true;
    fetchCmsSoftwareTools().then(items => {
      if (active) setCmsTools(items);
      setToolsLoaded(true);
    });
    fetchCmsCourseCodes().then(items => {
      if (active) setCmsCourseCodes(items);
    });
    fetchCmsTutorialVideos().then(items => {
      if (active) setCmsVideos(items);
      setVideosLoaded(true);
    });
    return () => { active = false; };
  }, []);

  const featuredTools = cmsTools.filter(t => FEATURED_TOOLS.includes(t.name));

  useEffect(() => {
    if (!activeTool && !activeVideo) return;
    const onKeyDown = (e) => {
      if (e.key !== 'Escape') return;
      if (activeVideo) closeVideoModal();
      else if (activeTool) closeToolModal();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [activeTool, activeVideo]);

  useEffect(() => () => { document.body.style.overflow = ""; }, []);

  function openToolModal(tool) {
    setToolLoading(true);
    setActiveTool(tool);
    document.body.style.overflow = "hidden";
  }

  function closeToolModal() {
    setActiveTool(null);
    document.body.style.overflow = "";
    if (toolIframeRef.current) {
      toolIframeRef.current.src = "about:blank";
    }
  }

  function openVideoModal(video) {
    setVideoLoading(true);
    setActiveVideo(video);
    document.body.style.overflow = "hidden";
  }

  function closeVideoModal() {
    setActiveVideo(null);
    document.body.style.overflow = "";
    if (videoIframeRef.current) {
      videoIframeRef.current.src = "about:blank";
    }
  }

  const embedUrl = activeTool ? GAS_URLS[activeTool.name] : "";

  return (
    <div className="py-12 sm:py-20 px-4">
      <div className="max-w-7xl mx-auto">
        <SectionHeading title="Software Solutions" subtitle="Custom tools built to support academic administration, student engagement, and educational assessment" />

        <div className="bg-card border border-border rounded-xl p-4 sm:p-6 mb-10">
          <div className="flex items-start gap-3">
            <Monitor className="w-5 h-5 text-gold shrink-0 mt-0.5" />
            <p className="text-sm text-muted-foreground">
              The following tools were developed to support academic administration, student engagement, educational assessment, and capacity-building workflows. Click any tool to open it.
            </p>
          </div>
        </div>

        {/* Student tools */}
        <div className="mb-16">
          <h2 className="font-heading text-2xl font-bold mb-6">Student Tools (University of Abuja)</h2>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {featuredTools.map(tool => (
              <FeaturedToolCard
                key={tool.name}
                tool={tool}
                onSelect={openToolModal}
                onPlayVideo={openVideoModal}
              />
            ))}
          </div>
        </div>

        {/* Course codes */}
        <div className="mb-16">
          <SectionHeading
            title="Course Codes (CanvasLite)"
            subtitle="Registered through a Course Participation tab? Click your course to open its CanvasLite page."
          />
          {COURSE_LEVEL_GROUPS.map(group => {
            const courses = cmsCourseCodes.filter(c => courseGroup(c.level) === group);
            if (courses.length === 0) return null;
            return (
              <div key={group} className="mb-8 last:mb-0">
                <h3 className="font-heading text-lg sm:text-xl font-semibold mb-4 flex items-center gap-2">
                  <span className="h-1 w-6 bg-gold rounded-full" />
                  {group}
                </h3>
                <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4">
                  {courses.map(course => (
                    <CourseCodeButton key={course.id} course={course} />
                  ))}
                </div>
              </div>
            );
          })}
          {moodleUrl && (
            <a
              href={moodleUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-gold text-navy font-semibold text-sm hover:bg-gold/90 transition-colors"
            >
              {moodleLabel}
              <ExternalLink className="w-4 h-4" />
            </a>
          )}
        </div>

        {/* Tutorial Videos */}
        <SectionHeading title="Tutorial Videos" subtitle="Step-by-step video guides for educational tools and software" />
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3 sm:gap-4">
          {cmsVideos.map(video => (
            <VideoCard key={video.title} video={video} onSelect={openVideoModal} />
          ))}
        </div>
      </div>

      {/* Tool Modal */}
      {activeTool && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-2 sm:p-4">
          <div className="absolute inset-0 bg-black/60" onClick={closeToolModal} />
          <div className="relative bg-card w-full max-w-5xl rounded-2xl shadow-2xl flex flex-col overflow-hidden h-[90dvh] sm:h-[85vh]">
            <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-navy">
              <h3 className="font-heading font-bold text-base md:text-lg text-gold truncate pr-2">
                {activeTool.name}
              </h3>
              <button onClick={closeToolModal} className="p-2 rounded-lg hover:bg-white/10 transition-colors shrink-0" aria-label="Close">
                <X className="w-5 h-5 text-white" />
              </button>
            </div>
            <div className="relative flex-1 w-full">
              {toolLoading && (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-card text-muted-foreground text-sm">
                  <Loader2 className="w-6 h-6 text-gold animate-spin" />
                  <span>Loading tool…</span>
                </div>
              )}
              <iframe
                ref={toolIframeRef}
                src={embedUrl}
                onLoad={() => setToolLoading(false)}
                className="w-full h-full border-0"
                title={`${activeTool.name} Form`}
              />
            </div>
          </div>
        </div>
      )}

      {/* Video Modal */}
      {activeVideo && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-2 sm:p-4">
          <div className="absolute inset-0 bg-black/60" onClick={closeVideoModal} />
          <div className="relative bg-card w-full max-w-5xl rounded-2xl shadow-2xl flex flex-col overflow-hidden h-[90dvh] sm:h-[85vh]">
            <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-navy">
              <h3 className="font-heading font-bold text-base md:text-lg text-gold truncate pr-2">
                {activeVideo.title}
              </h3>
              <button onClick={closeVideoModal} className="p-2 rounded-lg hover:bg-white/10 transition-colors shrink-0" aria-label="Close">
                <X className="w-5 h-5 text-white" />
              </button>
            </div>
            <div className="relative flex-1 w-full">
              {videoLoading && (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-card text-muted-foreground text-sm">
                  <Loader2 className="w-6 h-6 text-gold animate-spin" />
                  <span>Loading video…</span>
                </div>
              )}
              <iframe
                ref={videoIframeRef}
                src={driveEmbedUrl(activeVideo.url)}
                onLoad={() => setVideoLoading(false)}
                className="w-full h-full border-0"
                title={activeVideo.title}
                allow="autoplay; encrypted-media"
                allowFullScreen={false}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
