import React from 'react';
import { Link } from 'react-router-dom';
import { useSiteContent } from '@/lib/cms-client';
import { DEFAULT_FOOTER } from '@/lib/site-content-defaults';


export default function Footer() {
  const { data: content } = useSiteContent('footer');
  const copyright = content.copyright || DEFAULT_FOOTER.copyright;
  const disclaimer = content.disclaimer || DEFAULT_FOOTER.disclaimer;
  const creditName = content.creditName || DEFAULT_FOOTER.creditName;
  const socialLinks = String(content.socialLinks || DEFAULT_FOOTER.socialLinks)
    .split('\n')
    .map(line => line.trim().split('|').map(part => part.trim()))
    .filter(([name, url]) => name && url)
    .map(([name, url]) => ({ name, url }));

  return (
    <footer className="bg-card border-t border-border mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-12 pb-24 sm:py-12">
        <div className="flex flex-col md:flex-row gap-8 justify-between">
          {/* Connect */}
          <div>
            <h4 className="font-heading font-semibold mb-3 text-xs uppercase tracking-wider text-gold">Connect</h4>
            <div className="flex flex-wrap gap-4">
              {socialLinks.map(link => (
                <a
                  key={link.name}
                  href={link.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-muted-foreground hover:text-gold transition-colors whitespace-nowrap"
                >
                  {link.name}
                </a>
              ))}
            </div>
          </div>
        </div>

        <div className="mt-10 pt-6 border-t border-border flex flex-col items-center justify-center gap-4">
          <div className="flex flex-col sm:flex-row items-center gap-3 text-center sm:text-left">
            <img
              src="https://drive.google.com/thumbnail?id=1rovoohmsc10VxMnig2NbrDv5_aaH9ukJ&sz=w120"
              alt="CBS Logo"
              style={{ height: '38.4px' }} className="w-auto opacity-80"
              referrerPolicy="no-referrer"
            />
            <p className="text-xs text-muted-foreground">
              {copyright}
            </p>
          </div>
          <p className="text-xs text-muted-foreground text-center max-w-2xl">
            {disclaimer}
          </p>
          <p className="text-xs text-muted-foreground text-center">
            {creditName} |{' '}
            <Link to="/terms" className="hover:text-gold transition-colors">Terms of Service</Link>
          </p>
        </div>
      </div>
    </footer>
  );
}