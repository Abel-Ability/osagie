import React, { useState, useEffect, useRef } from 'react';
import { Lock, LogOut, ExternalLink, X, ShieldCheck, BarChart3 } from 'lucide-react';
import { ADMIN_APPS, ADMIN_USERNAME, adminEmbedUrl } from '@/lib/admin-config';
import { verifyAdmin } from '@/lib/admin-auth';
import { useAdminAuth } from '@/context/AdminAuthContext';
import SectionHeading from '@/components/shared/SectionHeading';

export default function Admin() {
  const { isAdmin, session, login, logout } = useAdminAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [activeApp, setActiveApp] = useState(null);
  const iframeRef = useRef(null);

  useEffect(() => {
    if (!session) return;
    const remaining = session.expiresAt - Date.now();
    if (remaining <= 0) {
      logout();
      return;
    }
    const timer = setTimeout(logout, remaining);
    return () => clearTimeout(timer);
  }, [session, logout]);

  useEffect(() => {
    if (!activeApp) return;
    const onKeyDown = event => {
      if (event.key === 'Escape') closeModal();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [activeApp]);

  const handleSubmit = async event => {
    event.preventDefault();
    setError('');
    setLoading(true);
    try {
      const valid = await verifyAdmin(username, password);
      if (!valid) {
        setError('Invalid username or password.');
        return;
      }
      setPassword('');
      setUsername('');
      login();
    } catch {
      setError('Could not verify credentials. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const openModal = app => {
    setActiveApp(app);
    document.body.style.overflow = 'hidden';
  };

  const closeModal = () => {
    setActiveApp(null);
    document.body.style.overflow = '';
    if (iframeRef.current) iframeRef.current.src = 'about:blank';
  };

  useEffect(() => () => { document.body.style.overflow = ''; }, []);

  if (!isAdmin) {
    return (
      <div className="min-h-[calc(100vh-4rem)] flex items-center justify-center px-4 py-20">
        <div className="w-full max-w-md bg-card border border-border rounded-xl shadow-xl overflow-hidden">
          <div className="bg-navy px-8 py-8 text-center">
            <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-gold/15 border border-gold/40 flex items-center justify-center">
              <Lock className="w-6 h-6 text-gold" />
            </div>
            <h1 className="font-heading text-2xl font-bold text-white">Admin Access</h1>
            <p className="text-sm text-white/70 mt-1">Dr. Abel U. Osagie — Portfolio</p>
          </div>

          <form onSubmit={handleSubmit} className="p-8 space-y-5">
            {error && (
              <div className="rounded-md border border-destructive/40 bg-destructive/10 text-destructive text-sm px-3 py-2" role="alert">
                {error}
              </div>
            )}
            <div className="space-y-2">
              <label htmlFor="admin-username" className="text-sm font-medium text-foreground">
                Username
              </label>
              <input
                id="admin-username"
                type="text"
                value={username}
                onChange={event => setUsername(event.target.value)}
                autoComplete="username"
                placeholder="Username"
                className="flex h-11 w-full rounded-md border border-input bg-background px-3 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-gold"
              />
            </div>
            <div className="space-y-2">
              <label htmlFor="admin-password" className="text-sm font-medium text-foreground">
                Password
              </label>
              <input
                id="admin-password"
                type="password"
                value={password}
                onChange={event => setPassword(event.target.value)}
                autoComplete="current-password"
                placeholder="••••••••"
                className="flex h-11 w-full rounded-md border border-input bg-background px-3 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-gold"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full h-11 rounded-lg bg-gold text-navy font-semibold hover:bg-gold/90 transition-colors disabled:opacity-60"
            >
              {loading ? 'Signing in…' : 'Sign In'}
            </button>
            <p className="text-xs text-muted-foreground text-center leading-relaxed">
              Access is restricted to the site administrator.
            </p>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="py-20 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-10">
          <div>
            <SectionHeading
              title="Admin Dashboard"
              subtitle="Restricted deployment links for administrative use."
            />
          </div>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1.5 text-sm text-muted-foreground">
              <ShieldCheck className="w-4 h-4 text-gold" />
              {ADMIN_USERNAME}
            </span>
            <button
              onClick={logout}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg border border-border text-sm font-medium hover:bg-muted transition-colors"
            >
              <LogOut className="w-4 h-4" />
              Sign Out
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {ADMIN_APPS.map(app => (
            <div
              key={app.id}
              className="bg-card border border-border rounded-xl p-6 flex flex-col hover:border-gold/40 hover:shadow-lg transition-all duration-300"
            >
              <div className="w-11 h-11 rounded-lg bg-gold/10 border border-gold/30 flex items-center justify-center mb-4">
                <BarChart3 className="w-5 h-5 text-gold" />
              </div>
              <h2 className="font-heading text-lg font-semibold text-foreground">{app.name}</h2>
              <p className="text-sm text-muted-foreground mt-2 flex-1">{app.description}</p>
              <p className="font-mono text-[11px] text-muted-foreground mt-3 truncate" title={app.folder}>
                {app.folder}
              </p>
              <div className="flex items-center gap-2 mt-5">
                <button
                  onClick={() => openModal(app)}
                  className="flex-1 px-4 py-2 bg-gold text-navy font-semibold text-sm rounded-lg hover:bg-gold/90 transition-colors"
                >
                  Open Dashboard
                </button>
                <a
                  href={app.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="p-2 rounded-lg border border-border hover:bg-muted transition-colors"
                  aria-label={`Open ${app.name} in a new tab`}
                >
                  <ExternalLink className="w-4 h-4" />
                </a>
              </div>
            </div>
          ))}
        </div>
      </div>

      {activeApp && (
        <div
          className="fixed inset-0 z-[100] bg-black/70 flex items-center justify-center p-4"
          onClick={closeModal}
        >
          <div
            className="w-full h-full max-w-7xl max-h-[92vh] bg-card border border-border rounded-xl overflow-hidden flex flex-col"
            onClick={event => event.stopPropagation()}
          >
            <div className="flex items-center justify-between px-5 py-3 bg-navy">
              <h2 className="font-heading text-lg font-semibold text-gold">{activeApp.name}</h2>
              <button
                onClick={closeModal}
                className="p-1.5 rounded-md text-white/80 hover:text-white hover:bg-white/10 transition-colors"
                aria-label="Close"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <iframe
              ref={iframeRef}
              src={adminEmbedUrl(activeApp.url)}
              className="flex-1 w-full border-0"
              title={`${activeApp.name} Dashboard`}
            />
          </div>
        </div>
      )}
    </div>
  );
}
