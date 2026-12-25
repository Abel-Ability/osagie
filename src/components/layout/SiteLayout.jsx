import React, { useEffect } from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import Header from './Header';
import Footer from './Footer';
import FloatingFYPButton from '@/components/FloatingFYPButton';
import AdminFloatingButton from '@/components/layout/AdminFloatingButton';
import ServiceRequestModal from '@/components/ServiceRequestModal';
import { ServiceRequestProvider, useServiceRequest } from '@/context/ServiceRequestContext';
import { useTheme } from '@/lib/ThemeProvider';
import { trackWebsiteVisit, isAdminBrowser } from '@/lib/admin-auth';

const VISIT_FLAG = 'osagie_visit_counted';

function isLocalOrPreviewUrl() {
  const host = window.location.hostname;
  if (!host) return true;
  if (host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '0.0.0.0') return true;
  if (host.endsWith('.local')) return true;
  if (/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host)) return true;
  return Boolean(import.meta.env.DEV);
}

function LayoutInner() {
  const { dark, toggle } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const { isOpen, type: requestType, close } = useServiceRequest();

  useEffect(() => {
    if (location.pathname.startsWith('/admin')) return;
    if (isLocalOrPreviewUrl() || isAdminBrowser()) return;
    try {
      if (sessionStorage.getItem(VISIT_FLAG)) return;
      sessionStorage.setItem(VISIT_FLAG, '1');
    } catch {
      return;
    }
    trackWebsiteVisit().catch(() => {});
  }, [location.pathname]);

  const openHireMe = (service = '') => {
    navigate('/contact', { state: service ? { service } : undefined });
  };

  return (
    <div className="min-h-screen flex flex-col">
      <Header isDark={dark} toggleTheme={toggle} onHireMe={() => openHireMe()} />
      {location.pathname !== '/admin' && <AdminFloatingButton />}
      {location.pathname === '/' && <FloatingFYPButton />}
      <main className="flex-1 pt-16">
        <Outlet context={{ openHireMe }} />
      </main>
      <Footer />
      <ServiceRequestModal isOpen={isOpen} type={requestType} onClose={close} />
    </div>
  );
}

export default function SiteLayout() {
  return (
    <ServiceRequestProvider>
      <LayoutInner />
    </ServiceRequestProvider>
  );
}
