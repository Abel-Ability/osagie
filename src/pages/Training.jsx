import React, { useState, useEffect } from 'react';
import { trainingProgrammes } from '@/lib/publications-data';
import { fetchCmsTraining } from '@/lib/cms-client';
import { Clock, Send } from 'lucide-react';
import SectionHeading from '@/components/shared/SectionHeading';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import { useServiceRequest } from '@/context/ServiceRequestContext';

function TrainingCard({ programme }) {
  const { ref, isVisible } = useScrollReveal();
  return (
    <div
      ref={ref}
      className={`bg-card border border-border rounded-xl p-6 hover:border-gold/40 hover:shadow-md transition-all duration-500 flex flex-col ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      }`}
    >
      <h3 className="text-display-sm font-semibold mb-2">{programme.title}</h3>
      <p className="text-sm text-muted-foreground mb-4 flex-1">{programme.description}</p>
      <div className="flex items-center gap-2 text-sm text-muted-foreground mb-5">
        <Clock className="w-4 h-4 text-gold" />
        <span>{programme.duration}</span>
      </div>
    </div>
  );
}

export default function Training() {
  const { open: openServiceModal } = useServiceRequest();
  const [programmes, setProgrammes] = useState(trainingProgrammes);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    fetchCmsTraining().then(items => {
      if (active) setProgrammes(items);
      setLoaded(true);
    });
    return () => { active = false; };
  }, []);

  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-7xl mx-auto section-px">
        <SectionHeading title="Training Programmes" subtitle="Professional development and capacity building opportunities" />
        <div className="grid md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {programmes.map(p => (
            <TrainingCard key={p.title} programme={p} />
          ))}
        </div>
        <div className="mt-10 text-center">
          <button
            onClick={() => openServiceModal('Interest')}
            className="inline-flex items-center gap-2 px-8 py-3 bg-gold text-white dark:text-navy font-bold rounded-lg hover:bg-gold/90 transition-all hover:shadow-lg hover:shadow-gold/20"
          >
            <Send className="w-4 h-4" /> Register Interest
          </button>
        </div>
      </div>
    </div>
  );
}
