import React from 'react';
import SectionHeading from '@/components/shared/SectionHeading';
import { Shield, Copyright, AlertTriangle, Ban } from 'lucide-react';
import { useSiteContent } from '@/lib/cms-client';
import { DEFAULT_TERMS } from '@/lib/site-content-defaults';
import Sections, { Section } from '@/components/layout/Sections';

export default function Terms() {
  const { data: content } = useSiteContent('terms');
  return (
    <div className="py-12 sm:py-20 px-4">
      <div className="max-w-4xl mx-auto">
        <SectionHeading
          title={content.heading || DEFAULT_TERMS.heading}
          subtitle={content.subtitle || DEFAULT_TERMS.subtitle}
        />

        <div className="bg-card border border-border rounded-xl p-6 sm:p-8 space-y-8">
          <Sections page="terms">
            <Section id="copyright">
              <section>
                <div className="flex items-center gap-3 mb-4">
                  <Copyright className="w-5 h-5 text-gold" />
                  <h2 className="text-lg font-heading font-semibold">Copyright Notice</h2>
                </div>
                <p className="text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: content.copyright || DEFAULT_TERMS.copyright }} />
              </section>
            </Section>

            <Section id="intellectual-property">
              <section>
                <div className="flex items-center gap-3 mb-4">
                  <Shield className="w-5 h-5 text-gold" />
                  <h2 className="text-lg font-heading font-semibold">Intellectual Property</h2>
                </div>
                <div className="terms-html text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: content.intellectualProperty || DEFAULT_TERMS.intellectualProperty }} />
              </section>
            </Section>

            <Section id="prohibited">
              <section>
                <div className="flex items-center gap-3 mb-4">
                  <Ban className="w-5 h-5 text-gold" />
                  <h2 className="text-lg font-heading font-semibold">Prohibited Activities</h2>
                </div>
                <div className="terms-html text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: content.prohibitedActivities || DEFAULT_TERMS.prohibitedActivities }} />
              </section>
            </Section>

            <Section id="authorized-use">
              <section>
                <div className="flex items-center gap-3 mb-4">
                  <AlertTriangle className="w-5 h-5 text-gold" />
                  <h2 className="text-lg font-heading font-semibold">Authorized Use</h2>
                </div>
                <p className="text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: content.authorizedUse || DEFAULT_TERMS.authorizedUse }} />
              </section>
            </Section>

            <Section id="enforcement">
              <section>
                <h2 className="text-lg font-heading font-semibold mb-4">Enforcement</h2>
                <p className="text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: content.enforcement || DEFAULT_TERMS.enforcement }} />
              </section>
            </Section>

            <Section id="permission">
              <section className="bg-muted/50 rounded-lg p-6">
                <h2 className="text-lg font-heading font-semibold mb-4">Request Permission</h2>
                <p className="text-muted-foreground leading-relaxed" dangerouslySetInnerHTML={{ __html: content.permissionContact || DEFAULT_TERMS.permissionContact }} />
              </section>
            </Section>
          </Sections>

          <p className="text-xs text-muted-foreground text-center pt-4 border-t border-border">
            {content.lastUpdated || DEFAULT_TERMS.lastUpdated}
          </p>
        </div>
      </div>
    </div>
  );
}
