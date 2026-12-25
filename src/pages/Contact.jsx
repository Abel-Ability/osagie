import React, { useState, useRef, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { Mail, Phone, Globe, Send, CheckCircle, Copy, CreditCard, Bitcoin, Upload } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Checkbox } from '@/components/ui/checkbox';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useToast } from '@/components/ui/use-toast';
import SectionHeading from '@/components/shared/SectionHeading';
import AcademicProfileLinks from '@/components/shared/AcademicProfileLinks';
import { submitFormSpark } from '@/lib/formspark';
import { trainingProgrammes } from '@/lib/publications-data';
import { useSiteContent } from '@/lib/cms-client';
import { DEFAULT_CONTACT } from '@/lib/site-content-defaults';
import { QRCodeSVG } from 'qrcode.react';
import { useScrollReveal } from '@/hooks/useScrollReveal';
import { uploadFile, isConfigured } from '@/lib/file-upload';

const CONTACT_FORM_ID = 'r8P1mA59S';
const PAYMENT_FORM_ID = 'JR6d7xQE8';

const cryptoPayments = [
  { coin: "USDT", network: "TRC20 (Tron)", address: "TDt3878oad85DEAMQWMS3n3U6gQ2netYgq", color: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400" },
  { coin: "Bitcoin (BTC)", network: "Bitcoin Network", address: "13AukfzT8EehBjvp9sLED2nskK3Qq7u1JR", color: "bg-orange-500/10 text-orange-600 dark:text-orange-400" },
  { coin: "Ethereum (ETH)", network: "ERC20", address: "0xf40c67b93d15238e45a302809c4bbd9f8020503b", color: "bg-blue-500/10 text-blue-600 dark:text-blue-400" },
  { coin: "DOGE", network: "BEP20", address: "0xf40c67b93d15238e45a302809c4bbd9f8020503b", color: "bg-yellow-500/10 text-yellow-600 dark:text-yellow-400" }
];

function CryptoCard({ crypto }) {
  const { toast } = useToast();
  const { ref, isVisible } = useScrollReveal();

  const copyAddress = () => {
    navigator.clipboard.writeText(crypto.address);
    toast({ title: "Address Copied!", description: `${crypto.coin} wallet address copied to clipboard.` });
  };

  const truncated = crypto.address.length > 20
    ? `${crypto.address.slice(0, 10)}...${crypto.address.slice(-8)}`
    : crypto.address;

  return (
    <div
      ref={ref}
      className={`bg-card border border-border rounded-xl p-5 hover:border-gold/40 transition-all duration-500 ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      }`}
    >
      <div className="flex items-center gap-3 mb-4">
        <div className={`w-10 h-10 rounded-full flex items-center justify-center ${crypto.color}`}>
          <Bitcoin className="w-5 h-5" />
        </div>
        <div>
          <h4 className="font-semibold text-sm">{crypto.coin}</h4>
          <span className="text-xs text-muted-foreground">{crypto.network}</span>
        </div>
      </div>
      <div className="bg-muted rounded-lg p-3 flex items-center gap-2 mb-3">
        <code className="text-xs font-mono flex-1 break-all">{truncated}</code>
        <button onClick={copyAddress} className="p-1.5 rounded-md hover:bg-background transition-colors shrink-0" aria-label="Copy address">
          <Copy className="w-4 h-4 text-gold" />
        </button>
      </div>
      <div className="w-full py-3 rounded-lg bg-white border border-border flex items-center justify-center">
        <QRCodeSVG
          value={crypto.address}
          size={128}
          level="M"
          includeMargin
          aria-label={`${crypto.coin} wallet QR code`}
        />
      </div>
    </div>
  );
}

const serviceOptions = [
  "GIS & Mapping", "Geophysical Surveys", "Data Analytics", "Consultancy",
  "Training & Capacity Building", "Conference Management", "Project Management",
  "Web Design", "Software Development", "Other"
];
const currencyOptions = ["NGN (Naira)", "USDT", "BTC", "ETH", "DOGE"];

export default function Contact() {
  const location = useLocation();
  const formRef = useRef(null);
  const confirmRef = useRef(null);
  const [submitted, setSubmitted] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [selectedService, setSelectedService] = useState(location.state?.service || '');
  const [selectedTraining, setSelectedTraining] = useState('');
  const [wantService, setWantService] = useState(!!location.state?.service);
  const [wantTraining, setWantTraining] = useState(false);
  const [expectedDate, setExpectedDate] = useState('');
  const [expectedStartDate, setExpectedStartDate] = useState('');
  const [serviceCurrency, setServiceCurrency] = useState('');
  const [serviceAmount, setServiceAmount] = useState('');
  const [trainingCurrency, setTrainingCurrency] = useState('');
  const [trainingAmount, setTrainingAmount] = useState('');
  const [confirmSubmitted, setConfirmSubmitted] = useState(false);
  const [pSending, setPSending] = useState(false);
  const [pError, setPError] = useState('');
  const [pSelectedCurrency, setPSelectedCurrency] = useState('');
  const [pPaymentFile, setPPaymentFile] = useState(null);
  const [pUploading, setPUploading] = useState(false);

  const { data: content } = useSiteContent('contact');
  const heading = content.heading || DEFAULT_CONTACT.heading;
  const subtitle = content.subtitle || DEFAULT_CONTACT.subtitle;
  const email = content.email || DEFAULT_CONTACT.email;
  const whatsapp = content.whatsapp || DEFAULT_CONTACT.whatsapp;
  const institution = content.institution || DEFAULT_CONTACT.institution;
  const successMessage = content.successMessage || DEFAULT_CONTACT.successMessage;
  const whatsappLink = `https://wa.me/${whatsapp.replace(/\D/g, '')}`;

  useEffect(() => {
    if (location.state?.service) {
      setSelectedService(location.state.service);
      setWantService(true);
    }
  }, [location.state]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSending(true);

    try {
      const entries = Object.fromEntries(new FormData(formRef.current));
      await submitFormSpark(CONTACT_FORM_ID, {
        name: entries.name || '',
        email: entries.email || '',
        phone: entries.phone || '',
        service: entries.service || '',
        training: entries.training || '',
        expected_date: entries.expected_date || '',
        expected_start_date: entries.expected_start_date || '',
        service_currency: entries.service_currency || '',
        service_amount: entries.service_amount || '',
        training_currency: entries.training_currency || '',
        training_amount: entries.training_amount || '',
        message: entries.message || '',
      });
      setSubmitted(true);
    } catch {
      setError('Failed to send. Please try again or email me directly.');
    } finally {
      setSending(false);
    }
  };

  const handleConfirmSubmit = async (e) => {
    e.preventDefault();
    setPError('');

    let evidenceUrl = '';

    if (pPaymentFile) {
      if (!isConfigured()) {
        setPError('File upload is not configured. Please configure IMGBB_API_KEY in src/lib/file-upload.js or remove the file.');
        return;
      }
      setPUploading(true);
      try {
        evidenceUrl = await uploadFile(pPaymentFile);
      } catch (err) {
        setPError('Failed to upload payment evidence: ' + (err.message || 'unknown error'));
        setPUploading(false);
        return;
      }
      setPUploading(false);
    }

    setPSending(true);
    try {
      const entries = Object.fromEntries(new FormData(confirmRef.current));
      await submitFormSpark(PAYMENT_FORM_ID, {
        name: entries.name || '',
        email: entries.email || '',
        service: entries.service || '',
        amount: entries.amount || '',
        currency: entries.currency || '',
        reference: entries.reference || '',
        payment_date: entries.payment_date || '',
        message: entries.message || '',
        payment_evidence_url: evidenceUrl,
      });
      setConfirmSubmitted(true);
    } catch {
      setPError('Failed to send confirmation. Please try again or email me directly.');
    } finally {
      setPSending(false);
    }
  };

  return (
    <div className="py-12 sm:py-20 px-4 section-py">
      <div className="max-w-6xl mx-auto section-px">
        <SectionHeading title={heading} subtitle={subtitle} />

        <div className="grid lg:grid-cols-5 gap-8">
          <div
            className="lg:col-span-3 bg-card border border-border rounded-2xl p-6 sm:p-8"
          >
            {submitted ? (
              <div className="flex flex-col items-center py-16 gap-4">
                <CheckCircle className="w-16 h-16 text-green-500" />
                <h3 className="font-heading text-xl font-semibold">Message Sent!</h3>
                <p className="text-center text-muted-foreground max-w-sm">
                  {successMessage}
                </p>
                <Button onClick={() => { setSubmitted(false); formRef.current?.reset(); setSelectedService(''); setSelectedTraining(''); setWantService(false); setWantTraining(false); setExpectedDate(''); setExpectedStartDate(''); setServiceCurrency(''); setServiceAmount(''); setTrainingCurrency(''); setTrainingAmount(''); }} variant="outline" className="mt-4">
                  Send Another Message
                </Button>
              </div>
            ) : (
              <form ref={formRef} onSubmit={handleSubmit} className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="contact-name">Full Name *</Label>
                    <Input id="contact-name" name="name" required placeholder="Your name" />
                  </div>
                  <div>
                    <Label htmlFor="contact-email">Email *</Label>
                    <Input id="contact-email" name="email" type="email" required placeholder="you@example.com" />
                  </div>
                </div>
                <div>
                  <Label htmlFor="contact-phone">Phone</Label>
                  <Input id="contact-phone" name="phone" type="tel" placeholder="+234..." />
                </div>
                <div className="space-y-3 border border-border rounded-lg p-4">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <Checkbox checked={wantService} onCheckedChange={setWantService} />
                    <span className="text-sm font-medium">Service Required</span>
                  </label>
                  {wantService && (
                    <div className="min-w-0 space-y-3 sm:pl-6">
                      <input type="hidden" name="service" value={selectedService} />
                      <Select value={selectedService} onValueChange={setSelectedService}>
                        <SelectTrigger><SelectValue placeholder="Select a service" /></SelectTrigger>
                        <SelectContent>
                          {serviceOptions.map(s => <SelectItem key={s} value={s}>{s}</SelectItem>)}
                        </SelectContent>
                      </Select>
                      <div>
                        <Label htmlFor="expected-date">Expected Date</Label>
                        <Input id="expected-date" name="expected_date" type="date" value={expectedDate} onChange={e => setExpectedDate(e.target.value)} />
                      </div>
                      <div className="space-y-2">
                        <Label>Amount Offering</Label>
                        <div className="flex flex-col gap-2 sm:flex-row">
                          <input type="hidden" name="service_currency" value={serviceCurrency} />
                          <Select value={serviceCurrency} onValueChange={setServiceCurrency}>
                            <SelectTrigger className="w-full sm:w-44 sm:shrink-0"><SelectValue placeholder="Currency" /></SelectTrigger>
                            <SelectContent>
                              {currencyOptions.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
                            </SelectContent>
                          </Select>
                          <Input name="service_amount" type="text" placeholder="Amount" value={serviceAmount} onChange={e => setServiceAmount(e.target.value)} className="flex-1" />
                        </div>
                      </div>
                    </div>
                  )}
                </div>
                <div className="space-y-3 border border-border rounded-lg p-4">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <Checkbox checked={wantTraining} onCheckedChange={setWantTraining} />
                    <span className="text-sm font-medium">Training Programme</span>
                  </label>
                  {wantTraining && (
                    <div className="min-w-0 space-y-3 sm:pl-6">
                      <input type="hidden" name="training" value={selectedTraining} />
                      <Select value={selectedTraining} onValueChange={setSelectedTraining}>
                        <SelectTrigger><SelectValue placeholder="Select a training programme" /></SelectTrigger>
                        <SelectContent>
                          {trainingProgrammes.map(p => <SelectItem key={p.title} value={p.title}>{p.title}</SelectItem>)}
                        </SelectContent>
                      </Select>
                      <div>
                        <Label htmlFor="expected-start-date">Expected Start Date</Label>
                        <Input id="expected-start-date" name="expected_start_date" type="date" value={expectedStartDate} onChange={e => setExpectedStartDate(e.target.value)} />
                      </div>
                      <div className="space-y-2">
                        <Label>Amount Offering</Label>
                        <div className="flex flex-col gap-2 sm:flex-row">
                          <input type="hidden" name="training_currency" value={trainingCurrency} />
                          <Select value={trainingCurrency} onValueChange={setTrainingCurrency}>
                            <SelectTrigger className="w-full sm:w-44 sm:shrink-0"><SelectValue placeholder="Currency" /></SelectTrigger>
                            <SelectContent>
                              {currencyOptions.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
                            </SelectContent>
                          </Select>
                          <Input name="training_amount" type="text" placeholder="Amount" value={trainingAmount} onChange={e => setTrainingAmount(e.target.value)} className="flex-1" />
                        </div>
                      </div>
                    </div>
                  )}
                </div>
                <div>
                  <Label htmlFor="contact-message">Message *</Label>
                  <Textarea id="contact-message" name="message" required rows={5} placeholder="Tell me about your project, research needs, or inquiry..." />
                </div>
                {error && <p className="text-sm text-red-500">{error}</p>}
                <Button type="submit" disabled={sending} className="w-full bg-gold text-white dark:text-navy hover:bg-gold/90 font-semibold">
                  {sending ? "Sending..." : <><Send className="w-4 h-4 mr-2" /> Send Message</>}
                </Button>
              </form>
            )}

            {/* Payment Confirmation */}
            <div className="bg-card border border-border rounded-2xl p-6 sm:p-8 mt-10">
              <div className="flex items-center gap-3 mb-6">
                <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center">
                  <CreditCard className="w-5 h-5 text-gold" />
                </div>
                <h3 className="font-heading text-xl font-semibold">Payment Confirmation</h3>
              </div>

              {confirmSubmitted ? (
                <div className="flex flex-col items-center py-10 gap-4">
                  <CheckCircle className="w-16 h-16 text-green-500" />
                  <p className="text-center text-muted-foreground max-w-md">
                    Thank you. Your payment confirmation has been received and will be verified within 24 hours. You will receive a confirmation email shortly.
                  </p>
                  <Button onClick={() => { setConfirmSubmitted(false); confirmRef.current?.reset(); setPError(''); setPSelectedCurrency(''); setPPaymentFile(null); }} variant="outline" className="mt-4">
                    Submit Another
                  </Button>
                </div>
              ) : (
                <form ref={confirmRef} onSubmit={handleConfirmSubmit} className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <Label>Full Name *</Label>
                      <Input name="name" required placeholder="Your full name" />
                    </div>
                    <div>
                      <Label>Email Address *</Label>
                      <Input name="email" type="email" required placeholder="you@example.com" />
                    </div>
                  </div>
                  <div>
                    <Label>Service/Training Paid For *</Label>
                    <Select value={selectedService} onValueChange={setSelectedService} required>
                      <SelectTrigger><SelectValue placeholder="Select service" /></SelectTrigger>
                      <SelectContent>
                        {serviceOptions.map(s => <SelectItem key={s} value={s}>{s}</SelectItem>)}
                      </SelectContent>
                    </Select>
                    <input type="hidden" name="service" value={selectedService} />
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <Label>Amount Paid *</Label>
                      <Input name="amount" required placeholder="e.g. 50000" />
                    </div>
                    <div>
                      <Label>Currency *</Label>
                      <Select value={pSelectedCurrency} onValueChange={setPSelectedCurrency} required>
                        <SelectTrigger><SelectValue placeholder="Select currency" /></SelectTrigger>
                        <SelectContent>
                          {currencyOptions.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
                        </SelectContent>
                      </Select>
                      <input type="hidden" name="currency" value={pSelectedCurrency} />
                    </div>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <Label>Transaction Reference / Hash *</Label>
                      <Input name="reference" required placeholder="Reference or hash" />
                    </div>
                    <div>
                      <Label>Date of Payment *</Label>
                      <Input name="payment_date" type="date" required />
                    </div>
                  </div>
                  <div>
                    <Label>Additional Notes / Message</Label>
                    <Textarea name="message" placeholder="Any additional information..." rows={3} />
                  </div>
                  <div>
                    <Label>Upload Payment Evidence</Label>
                    <div className="flex flex-wrap items-center gap-3">
                      <label className="inline-flex items-center gap-2 px-4 py-2.5 border border-border rounded-lg cursor-pointer hover:bg-muted transition-colors text-sm font-medium max-w-full">
                        <Upload className="w-4 h-4 text-gold shrink-0" />
                        <span className="truncate">{pPaymentFile ? pPaymentFile.name : 'Choose file'}</span>
                        <input
                          type="file"
                          accept="image/*,.pdf"
                          className="hidden"
                          onChange={(e) => setPPaymentFile(e.target.files[0] || null)}
                        />
                      </label>
                      {pPaymentFile && (
                        <button
                          type="button"
                          onClick={() => setPPaymentFile(null)}
                          className="text-xs text-muted-foreground hover:text-red-500 transition-colors"
                        >
                          Remove
                        </button>
                      )}
                    </div>
                    <p className="text-xs text-muted-foreground mt-1.5">Accepted: images or PDF (max 10 MB). File will be uploaded to secure storage.</p>
                  </div>
                  {pError && <p className="text-sm text-red-500">{pError}</p>}
                  <Button type="submit" disabled={pSending || pUploading} className="w-full bg-gold text-white dark:text-navy hover:bg-gold/90 font-semibold">
                    {pUploading ? "Uploading evidence..." : pSending ? "Submitting..." : "Submit Confirmation"}
                  </Button>
                </form>
              )}
            </div>
          </div>

          <div className="lg:col-span-2 space-y-6">
            <div className="bg-card border border-border rounded-2xl p-6">
              <h3 className="font-heading text-lg font-semibold mb-5">Contact Information</h3>
              <div className="space-y-4">
                <a href={`mailto:${email}`} className="flex items-start gap-3 group">
                  <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center shrink-0">
                    <Mail className="w-5 h-5 text-gold" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-medium">Email</p>
                    <p className="text-sm text-muted-foreground group-hover:text-gold transition-colors break-all">{email}</p>
                  </div>
                </a>
                <a href={whatsappLink} target="_blank" rel="noopener noreferrer" className="flex items-start gap-3 group">
                  <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center shrink-0">
                    <Phone className="w-5 h-5 text-gold" />
                  </div>
                  <div>
                    <p className="text-sm font-medium">WhatsApp</p>
                    <p className="text-sm text-muted-foreground group-hover:text-gold transition-colors">{whatsapp}</p>
                  </div>
                </a>
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 rounded-lg bg-gold/10 flex items-center justify-center shrink-0">
                    <Globe className="w-5 h-5 text-gold" />
                  </div>
                  <div>
                    <p className="text-sm font-medium">Institution</p>
                    <p className="text-sm text-muted-foreground">{institution}</p>
                  </div>
                </div>
              </div>
            </div>

            <div className="bg-card border border-border rounded-2xl p-6">
              <h3 className="font-heading text-lg font-semibold mb-4">Academic Profiles</h3>
              <AcademicProfileLinks compact />
            </div>

          </div>
        </div>
      </div>
    </div>
  );
}

