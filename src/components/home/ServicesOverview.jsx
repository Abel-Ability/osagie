import React from 'react';
import { Link } from 'react-router-dom';
import { Map, Activity, BarChart3, Briefcase, GraduationCap, Globe, ArrowRight } from 'lucide-react';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import SectionHeading from '@/components/shared/SectionHeading';
import { useCmsItems, normalizeServiceCard, useSiteContent } from '@/lib/cms-client';
import { DEFAULT_SERVICES_OVERVIEW } from '@/lib/site-content-defaults';
import { services as defaultServices } from '@/lib/publications-data';

const iconMap = { Map, Activity, BarChart3, Briefcase, GraduationCap, Globe };

export default function ServicesOverview() {
  const { data: content } = useSiteContent('home', 'services-overview');
  const services = useCmsItems('Services', normalizeServiceCard, defaultServices);
  const topServices = services.slice(0, 6).map(s => ({
    icon: iconMap[s.icon] ? s.icon : 'Globe',
    title: s.title,
    desc: s.description,
  }));

  return (
    <section className="py-16 sm:py-20 px-4 section-py">
      <div className="max-w-7xl mx-auto section-px">
        <SectionHeading
          title={content.heading || DEFAULT_SERVICES_OVERVIEW.heading}
          subtitle={content.subtitle || DEFAULT_SERVICES_OVERVIEW.subtitle}
        />
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
          {topServices.map(s => (
            <ServiceCard key={s.title} service={s} />
          ))}
        </div>
        <div className="text-center mt-8 sm:mt-10">
          <Link to="/services" className="inline-flex items-center gap-2 text-gold hover:underline font-medium hover-scale">
            View All Services <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>
    </section>
  );
}

function ServiceCard({ service }) {
  const { ref, isVisible } = useScrollReveal();
  const Icon = iconMap[service.icon];
  return (
    <div
      ref={ref}
      className={`group card-clean p-5 sm:p-6 text-center hover-lift ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      } transition-all duration-700`}
    >
      <div className="w-12 h-12 mx-auto rounded-xl bg-gold/10 flex items-center justify-center mb-4 group-hover:bg-gold/20 transition-colors">
        <Icon className="w-6 h-6 text-gold" />
      </div>
      <h3 className="text-display-sm font-semibold mb-1">{service.title}</h3>
      <p className="text-xs sm:text-sm text-muted-foreground">{service.desc}</p>
    </div>
  );
}