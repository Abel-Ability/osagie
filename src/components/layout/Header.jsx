import React, { useState, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Menu, X, Sparkles } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import ThemeToggle from './ThemeToggle';
import { useSiteContent, useTextMap } from '@/lib/cms-client';
import { DEFAULT_HERO, DEFAULT_NAV, DEFAULT_IDENTITY } from '@/lib/site-content-defaults';

const NAV_ROUTES = [
  { key: 'home', path: "/" },
  { key: 'about', path: "/about" },
  { key: 'publications', path: "/publications" },
  { key: 'gallery', path: "/gallery" },
  { key: 'software', path: "/software" },
  { key: 'studentTools', path: "/student-tools" },
  { key: 'services', path: "/services" }
];

export default function Header({ isDark, toggleTheme, onHireMe }) {
  const { data: heroContent } = useSiteContent('home', 'hero');
  const { values: nav } = useTextMap('site', 'nav', DEFAULT_NAV);
  const { values: identity } = useTextMap('site', 'identity', DEFAULT_IDENTITY);
  const navLinks = NAV_ROUTES.map(route => ({ path: route.path, label: nav[route.key] }));
  const contactLabel = nav.contact;
  const siteName = heroContent.siteName || identity.fullName || DEFAULT_HERO.siteName;
  const nameParts = siteName.trim().split(/\s+/);
  const lastName = nameParts.length > 1 ? nameParts.pop() : '';
  const firstPart = nameParts.join(' ');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => { setMobileOpen(false); }, [location.pathname]);

  // Lock body scroll when mobile menu is open
  useEffect(() => {
    if (mobileOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
    return () => { document.body.style.overflow = ''; };
  }, [mobileOpen]);

  return (
    <>
      <header
        className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
          scrolled
            ? 'bg-background/95 shadow-sm border-b border-border'
            : 'bg-transparent'
        }`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <Link to="/" className="flex items-center gap-2 shrink-0 min-w-0 mr-4">
              <span className="font-heading text-base sm:text-xl font-bold tracking-tight whitespace-nowrap">
                {firstPart} {lastName && <span className="text-gold">{lastName}</span>}
              </span>
            </Link>

            {/* Desktop Nav */}
            <nav className="hidden lg:flex items-center gap-3" aria-label="Main navigation">
              {navLinks.map(link => (
                <Link
                  key={link.path}
                  to={link.path}
                  className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                    location.pathname === link.path
                      ? 'text-gold bg-gold/10'
                      : 'text-muted-foreground hover:text-foreground hover:bg-muted'
                  }`}
                >
                  {link.label}
                </Link>
              ))}
            </nav>

            {/* Right actions */}
            <div className="flex items-center gap-2">
              <button
                onClick={onHireMe}
                className="hidden sm:flex items-center gap-1.5 px-3 py-2 text-muted-foreground font-medium text-sm rounded-md hover:text-foreground hover:bg-muted transition-all duration-200"
              >
                <Sparkles className="w-4 h-4" />
                {contactLabel}
              </button>
              <ThemeToggle isDark={isDark} toggle={toggleTheme} />
              <Link
                to="/admin"
                className={`hidden lg:inline-flex px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                  location.pathname === '/admin'
                    ? 'text-gold bg-gold/10'
                    : 'text-muted-foreground hover:text-foreground hover:bg-muted'
                }`}
              >
                Admin
              </Link>
              <button
                onClick={() => setMobileOpen(!mobileOpen)}
                className="lg:hidden p-2 rounded-md hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold"
                aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
                aria-expanded={mobileOpen}
              >
                {mobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Mobile Nav — fullscreen overlay (tass2026 pattern) */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="fixed inset-0 z-40 bg-background flex flex-col justify-center overflow-y-auto pt-20 pb-8 px-6 sm:px-10"
            role="dialog"
            aria-modal="true"
            aria-label="Mobile navigation"
          >
            <div className="space-y-1">
              {navLinks.map((link, i) => (
                <motion.div
                  key={link.path}
                  initial={{ opacity: 0, x: -30 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.05 }}
                >
                  <Link
                    to={link.path}
                    className={`block py-2 sm:py-3 text-2xl sm:text-3xl font-heading font-bold transition-colors focus-visible:outline-none focus-visible:text-gold ${
                      location.pathname === link.path
                        ? 'text-gold'
                        : 'text-foreground hover:text-gold'
                    }`}
                    aria-current={location.pathname === link.path ? 'page' : undefined}
                  >
                    {link.label}
                  </Link>
                </motion.div>
              ))}
            </div>

            <motion.div
              initial={{ opacity: 0, x: -30 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: navLinks.length * 0.05 }}
            >
              <Link
                to="/admin"
                className={`block py-2 sm:py-3 text-2xl sm:text-3xl font-heading font-bold transition-colors focus-visible:outline-none focus-visible:text-gold ${
                  location.pathname === '/admin'
                    ? 'text-gold'
                    : 'text-foreground hover:text-gold'
                }`}
                aria-current={location.pathname === '/admin' ? 'page' : undefined}
              >
                Admin
              </Link>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: navLinks.length * 0.05 + 0.1 }}
              className="mt-6 sm:mt-8"
            >
              <button
                onClick={() => { setMobileOpen(false); onHireMe(); }}
                className="flex items-center justify-center gap-2 px-6 py-3 bg-gold text-white dark:text-navy font-semibold text-base sm:text-lg rounded-xl"
              >
                <Sparkles className="w-5 h-5" />
                {contactLabel}
              </button>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

