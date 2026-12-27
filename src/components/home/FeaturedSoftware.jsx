import React from 'react';
import { Link } from 'react-router-dom';
import { softwareTools } from '@/lib/publications-data';
import { ArrowRight } from 'lucide-react';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import SectionHeading from '@/components/shared/SectionHeading';
import { useCmsItems, normalizeSoftwareTool, useSiteContent } from '@/lib/cms-client';
import { DEFAULT_HOME_TOOLS } from '@/lib/site-content-defaults';

export default function FeaturedSoftware() {
  const tools = useCmsItems('Course_Participation', normalizeSoftwareTool, softwareTools);
  // Featured rows win; otherwise the first three tools.
  const chosen = tools.filter(tool => tool.featured);
  const featured = (chosen.length ? chosen : tools).slice(0, 3);
  const { data: content } = useSiteContent('home', 'tools');
  const heading = content.heading || DEFAULT_HOME_TOOLS.heading;
  const subtitle = content.subtitle || DEFAULT_HOME_TOOLS.subtitle;

  return (
    <section className="py-16 sm:py-20 px-4 bg-card/50 section-py">
      <div className="max-w-7xl mx-auto section-px">
        <SectionHeading title={heading} subtitle={subtitle} />
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 sm:gap-6">
          {featured.map(tool => (
            <ToolCard key={tool.name || tool.id} tool={tool} />
          ))}
        </div>
        <div className="text-center mt-8 sm:mt-10">
          <Link to="/student-tools" className="inline-flex items-center gap-2 text-gold hover:underline font-medium hover-scale">
            View Student Tools <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>
    </section>
  );
}

function ToolCard({ tool }) {
  const { ref, isVisible } = useScrollReveal();
  return (
    <Link
      to="/student-tools"
      ref={ref}
      className={`block card-clean p-6 hover-lift cursor-pointer ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      } transition-all duration-700`}
    >
      <h3 className="text-display-sm font-semibold mb-2">{tool.name}</h3>
      <p className="text-sm text-muted-foreground">{tool.description}</p>
    </Link>
  );
}