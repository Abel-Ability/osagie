import React from 'react';
import HeroSection from '@/components/home/HeroSection';
import StatsBar from '@/components/home/StatsBar';
import FeaturedPublications from '@/components/home/FeaturedPublications';
import FeaturedGallery from '@/components/home/FeaturedGallery';
import ServicesOverview from '@/components/home/ServicesOverview';
import FeaturedSoftware from '@/components/home/FeaturedSoftware';
import AnnouncementMarquee from '@/components/AnnouncementMarquee';
import Sections, { Section } from '@/components/layout/Sections';

export default function Home() {
  return (
    <div>
      <AnnouncementMarquee />
      <Sections page="home">
        <Section id="hero"><HeroSection /></Section>
        <Section id="stats"><StatsBar /></Section>
        <Section id="featured-publications"><FeaturedPublications /></Section>
        <Section id="featured-gallery"><FeaturedGallery /></Section>
        <Section id="services-overview"><ServicesOverview /></Section>
        <Section id="featured-software"><FeaturedSoftware /></Section>
      </Sections>
    </div>
  );
}
