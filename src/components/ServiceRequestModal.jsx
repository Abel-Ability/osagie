import React, { useEffect, useState } from 'react';
import { X, Loader2, CheckCircle2 } from 'lucide-react';
import { submitServiceRequest } from '@/lib/admin-auth';

const TYPE_OPTIONS = [
  { value: 'Service', label: 'Request a service' },
  { value: 'Training', label: 'Training' },
  { value: 'Interest', label: 'Register interest' },
  { value: 'General', label: 'General message' },
];

const EMPTY_FORM = {
  name: '',
  email: '',
  phone: '',
  service: '',
  details: '',
  website: '',
};

const inputClass =
  'w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-gold/50';

export default function ServiceRequestModal({ isOpen, onClose, type = 'Service' }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [requestType, setRequestType] = useState(type);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [sent, setSent] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setForm(EMPTY_FORM);
    setRequestType(TYPE_OPTIONS.some(opt => opt.value === type) ? type : 'Service');
    setSending(false);
    setError('');
    setSent(false);
  }, [isOpen, type]);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = '';
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const update = (field) => (e) => setForm(prev => ({ ...prev, [field]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (sending) return;
    setError('');
    if (!form.name.trim()) return setError('Please enter your name.');
    if (!form.email.trim() && !form.phone.trim()) {
      return setError('Please enter your email or phone number.');
    }
    if (!form.details.trim()) return setError('Please enter details for your request.');
    setSending(true);
    try {
      const data = await submitServiceRequest({
        type: requestType,
        name: form.name,
        email: form.email,
        phone: form.phone,
        service: form.service,
        details: form.details,
        website: form.website,
      });
      if (!data?.success) {
        setError(data?.message || 'Could not send your request. Please try again.');
        return;
      }
      setSent(true);
    } catch (err) {
      setError(err.message || 'Could not send your request. Please try again.');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-2 sm:p-4">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative bg-card w-full max-w-xl rounded-2xl shadow-2xl flex flex-col overflow-hidden max-h-[92dvh]">
        <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-navy">
          <h3 className="font-heading font-bold text-base md:text-lg text-gold">
            Service &amp; Training Request
          </h3>
          <button onClick={onClose} className="p-2 rounded-lg hover:bg-white/10 transition-colors" aria-label="Close">
            <X className="w-5 h-5 text-white" />
          </button>
        </div>

        <div className="overflow-y-auto p-5 sm:p-6">
          {sent ? (
            <div className="py-8 text-center space-y-3">
              <CheckCircle2 className="w-12 h-12 text-gold mx-auto" />
              <h4 className="font-heading text-xl font-bold">Request sent</h4>
              <p className="text-sm text-muted-foreground">
                Thank you. Your request was sent. I will reply soon.
              </p>
              <button
                onClick={onClose}
                className="mt-2 px-6 py-2.5 bg-gold text-white dark:text-navy font-semibold rounded-lg hover:bg-gold/90 transition-colors"
              >
                Close
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4" noValidate>
              <div>
                <label htmlFor="sr-type" className="block text-sm font-medium mb-1.5">Request type</label>
                <select
                  id="sr-type"
                  value={requestType}
                  onChange={(e) => setRequestType(e.target.value)}
                  className={inputClass}
                >
                  {TYPE_OPTIONS.map(opt => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="sr-name" className="block text-sm font-medium mb-1.5">Full name *</label>
                  <input id="sr-name" type="text" value={form.name} onChange={update('name')} required maxLength={120} className={inputClass} placeholder="Your name" />
                </div>
                <div>
                  <label htmlFor="sr-service" className="block text-sm font-medium mb-1.5">Service or topic</label>
                  <input id="sr-service" type="text" value={form.service} onChange={update('service')} maxLength={160} className={inputClass} placeholder="e.g. Data analysis" />
                </div>
                <div>
                  <label htmlFor="sr-email" className="block text-sm font-medium mb-1.5">Email</label>
                  <input id="sr-email" type="email" value={form.email} onChange={update('email')} maxLength={160} className={inputClass} placeholder="you@example.com" />
                </div>
                <div>
                  <label htmlFor="sr-phone" className="block text-sm font-medium mb-1.5">Phone / WhatsApp</label>
                  <input id="sr-phone" type="tel" value={form.phone} onChange={update('phone')} maxLength={40} className={inputClass} placeholder="+234..." />
                </div>
              </div>

              <div>
                <label htmlFor="sr-details" className="block text-sm font-medium mb-1.5">Details *</label>
                <textarea
                  id="sr-details"
                  value={form.details}
                  onChange={update('details')}
                  required
                  maxLength={2000}
                  rows={4}
                  className={inputClass}
                  placeholder="Tell me what you need"
                />
              </div>

              <div className="hidden" aria-hidden="true">
                <label htmlFor="sr-website">Website</label>
                <input id="sr-website" type="text" tabIndex={-1} autoComplete="off" value={form.website} onChange={update('website')} />
              </div>

              {error && (
                <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 text-destructive text-sm px-3 py-2">
                  {error}
                </div>
              )}

              <div className="flex items-center justify-end gap-2 pt-1">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-4 py-2 rounded-lg border border-border text-sm font-medium hover:bg-muted transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={sending}
                  className="inline-flex items-center gap-2 px-5 py-2 rounded-lg bg-gold text-white dark:text-navy text-sm font-semibold hover:bg-gold/90 transition-colors disabled:opacity-60"
                >
                  {sending && <Loader2 className="w-4 h-4 animate-spin" />}
                  {sending ? 'Sending…' : 'Send request'}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}

