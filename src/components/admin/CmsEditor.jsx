import React, { useState, useEffect, useCallback } from 'react';
import {
  Plus, Edit2, Trash2, CheckCircle2, Ban, ArrowUp, ArrowDown,
  RefreshCw, Copy, X as XIcon,
} from 'lucide-react';
import {
  cmsList, cmsAdd, cmsUpdate, cmsDelete, cmsReorder,
} from '@/lib/admin-auth';
import { useToast } from '@/components/ui/use-toast';

const TAB_LABELS = {
  Announcements: 'Announcements',
  Course_Participation: 'Course/Training Participation',
  Software: 'Software — App Cards',
  Courses: 'Courses',
  Tutorial_Videos: 'Tutorial Videos',
  Publications: 'Publications',
  Gallery: 'Gallery',
  Training: 'Training Programmes',
  Admin_Apps: 'Admin Apps',
  About_Qualifications: 'About — Academic Qualifications',
  About_Interests: 'About — Research Interests',
  About_Associations: 'About — Professional Associations',
  Services: 'Services — Service Cards',
};

const TAB_ICONS = {
  Announcements: Plus,
  Course_Participation: Plus,
  Software: Plus,
  Courses: Plus,
  Tutorial_Videos: Plus,
  Publications: Plus,
  Gallery: Plus,
  Training: Plus,
  Admin_Apps: Plus,
  About_Qualifications: Plus,
  About_Interests: Plus,
  About_Associations: Plus,
  Services: Plus,
};

const DEFAULT_FORM = {
  Id: '', Title: '', Content: '', Notes: '', URL: '', Active: true, Featured: false,
  Date: '', Category: '', Image: '', Year: '', Authors: '',
  Journal: '', Abstract: '', Degree: '', Field: '', Institution: '',
  Description: '', Icon: '', Level: '', Code: '',
};

const FIELD_CONFIG = {
  Announcements: [
    { key: 'Date', label: 'Date', placeholder: 'e.g. 2025-06-01', type: 'text' },
    { key: 'Title', label: 'Title', placeholder: 'Title', type: 'text', required: true },
    { key: 'Content', label: 'Content', placeholder: 'Content / Description', type: 'text', multiline: true },
    { key: 'Category', label: 'Category', placeholder: 'Category (optional)', type: 'text' },
    { key: 'Notes', label: 'Notes', placeholder: 'Notes (optional)', type: 'text' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Course_Participation: [
    { key: 'Title', label: 'Title / Name', placeholder: 'Title / Name', type: 'text', required: true },
    { key: 'Content', label: 'Content', placeholder: 'Content / Description', type: 'text', multiline: true },
    { key: 'Image', label: 'Image / Video URL', placeholder: 'Image URL / Video URL (optional)', type: 'text' },
    { key: 'Notes', label: 'Features', placeholder: 'Features (semicolon separated)', type: 'text' },
    { key: 'URL', label: 'URL', placeholder: 'Tool URL (optional)', type: 'text' },
    { key: 'Featured', label: 'Show on Home page', type: 'checkbox' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Software: [
    { key: 'Title', label: 'Title / Name', placeholder: 'Title / Name', type: 'text', required: true },
    { key: 'Content', label: 'Content', placeholder: 'Content / Description', type: 'text', multiline: true },
    { key: 'Image', label: 'Image / Video URL', placeholder: 'Image URL / Video URL (optional)', type: 'text' },
    { key: 'Notes', label: 'Features', placeholder: 'Features (semicolon separated)', type: 'text' },
    { key: 'URL', label: 'URL', placeholder: 'Tool URL (optional)', type: 'text' },
    { key: 'Featured', label: 'Show on Home page', type: 'checkbox' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Courses: [
    { key: 'Code', label: 'Code', placeholder: 'e.g. PHY101', type: 'text', required: true },
    { key: 'Title', label: 'Title', placeholder: 'Course title', type: 'text', required: true },
    { key: 'URL', label: 'URL', placeholder: 'Course URL (optional)', type: 'text' },
    { key: 'Level', label: 'Level', placeholder: 'e.g. Professional (blank = infer from code)', type: 'text' },
    { key: 'Active', label: 'Active (yes = clickable card)', type: 'checkbox' },
  ],
  Tutorial_Videos: [
    { key: 'Title', label: 'Title', placeholder: 'Title', type: 'text', required: true },
    { key: 'URL', label: 'URL', placeholder: 'Video URL (optional)', type: 'text' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Publications: [
    { key: 'Year', label: 'Year', placeholder: 'Year', type: 'number' },
    { key: 'Authors', label: 'Authors', placeholder: 'Authors', type: 'text' },
    { key: 'Title', label: 'Title', placeholder: 'Title', type: 'text', required: true },
    { key: 'Journal', label: 'Journal', placeholder: 'Journal Name (optional)', type: 'text' },
    { key: 'Category', label: 'Category', placeholder: 'Category / Research Area (optional)', type: 'text' },
    { key: 'Abstract', label: 'Abstract', placeholder: 'Abstract', type: 'text', multiline: true },
    { key: 'URL', label: 'URL', placeholder: 'Download URL (optional)', type: 'text' },
    { key: 'DOI', label: 'DOI', placeholder: 'DOI URL (optional)', type: 'text' },
    { key: 'Featured', label: 'Show on Home page', type: 'checkbox' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Gallery: [
    { key: 'Title', label: 'Title', placeholder: 'Title', type: 'text', required: true },
    { key: 'Content', label: 'Content', placeholder: 'Content / Description', type: 'text', multiline: true },
    { key: 'Category', label: 'Category', placeholder: 'Category (optional)', type: 'text' },
    { key: 'Notes', label: 'Subcategory', placeholder: 'Subcategory (optional)', type: 'text' },
    { key: 'URL', label: 'Image URL', placeholder: 'Image URL (optional)', type: 'text' },
    { key: 'Featured', label: 'Show on Home page', type: 'checkbox' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Training: [
    { key: 'Title', label: 'Title', placeholder: 'Title', type: 'text', required: true },
    { key: 'Content', label: 'Content', placeholder: 'Content / Description', type: 'text', multiline: true },
    { key: 'Notes', label: 'Duration', placeholder: 'Duration (e.g. 2-3 weeks)', type: 'text' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Admin_Apps: [
    { key: 'Title', label: 'Title', placeholder: 'Title', type: 'text', required: true },
    { key: 'Content', label: 'Content', placeholder: 'Content / Description', type: 'text', multiline: true },
    { key: 'Notes', label: 'Roles', placeholder: 'Roles (semicolon separated)', type: 'text' },
    { key: 'URL', label: 'URL', placeholder: 'App URL (optional)', type: 'text' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Site_Content: [
    { key: 'Page', label: 'Page', placeholder: 'e.g. home, about', type: 'text', required: true },
    { key: 'Section', label: 'Section', placeholder: 'e.g. hero, biography', type: 'text', required: true },
    { key: 'Label', label: 'Label / Key', placeholder: 'e.g. siteName, openingMessage', type: 'text', required: true },
    { key: 'Value', label: 'Value', placeholder: 'Enter the text content', type: 'text', multiline: true },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
    { key: 'Order', label: 'Order', placeholder: 'Sort order', type: 'number' },
  ],
  About_Qualifications: [
    { key: 'Degree', label: 'Degree', placeholder: 'e.g. PhD', type: 'text', required: true },
    { key: 'Field', label: 'Field', placeholder: 'e.g. Geophysics', type: 'text' },
    { key: 'Institution', label: 'Institution', placeholder: 'e.g. Universiti Sains Malaysia', type: 'text' },
    { key: 'Year', label: 'Year', placeholder: 'e.g. 2020', type: 'text' },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  About_Interests: [
    { key: 'Title', label: 'Name', placeholder: 'e.g. Seismology', type: 'text', required: true },
    { key: 'Description', label: 'Description', placeholder: 'Description', type: 'text', multiline: true },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  About_Associations: [
    { key: 'Title', label: 'Name', placeholder: 'e.g. Nigeria Institute of Physics (MNIP)', type: 'text', required: true },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
  Services: [
    { key: 'Icon', label: 'Icon', placeholder: 'Map, Activity, BarChart3, Briefcase, GraduationCap, Users, FolderKanban, Globe', type: 'text' },
    { key: 'Title', label: 'Title', placeholder: 'Title', type: 'text', required: true },
    { key: 'Content', label: 'Description', placeholder: 'Description', type: 'text', multiline: true },
    { key: 'Notes', label: 'Subservices', placeholder: 'Subservices (semicolon separated)', type: 'text', multiline: true },
    { key: 'Active', label: 'Active / Visible', type: 'checkbox' },
  ],
};

function StatusMessage({ status }) {
  if (!status) return null;
  return (
    <div
      role="alert"
      className={`rounded-md border px-3 py-2 text-sm ${
        status.type === 'error'
          ? 'border-destructive/40 bg-destructive/10 text-destructive'
          : 'border-primary/40 bg-primary/10 text-foreground'
      }`}
    >
      {status.message}
    </div>
  );
}

export default function CmsEditor({ tab, token }) {
  const { toast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({ ...DEFAULT_FORM });
  const [creating, setCreating] = useState(false);
  const [savingIds, setSavingIds] = useState(new Set());
  const hasActiveField = (FIELD_CONFIG[tab] || []).some(f => f.key === 'Active');

  const load = useCallback(async () => {
    setLoading(true);
    setStatus(null);
    try {
      const data = await cmsList(tab);
      if (data?.success) {
        setItems(data.items || []);
      } else {
        setStatus({ type: 'error', message: data?.message || 'Could not load items.' });
        toast({ title: 'Load failed', description: data?.message || 'Could not load items.', variant: 'destructive' });
      }
    } catch (err) {
      setStatus({ type: 'error', message: err.message });
      toast({ title: 'Load failed', description: err.message, variant: 'destructive' });
    } finally {
      setLoading(false);
    }
  }, [tab, toast]);

  useEffect(() => { load(); }, [load]);

  const runAction = useCallback(async (fn, successMessage, refresh = true) => {
    setStatus(null);
    try {
      const data = await fn();
      if (!data?.success) {
        setStatus({ type: 'error', message: data?.message || 'Action failed.' });
        toast({ title: 'Action failed', description: data?.message || 'Action failed.', variant: 'destructive' });
        return false;
      }
      setStatus({ type: 'success', message: successMessage || data.message || 'Done.' });
      toast({ title: 'Done', description: successMessage || data.message || 'Done.' });
      if (refresh) await load();
      setTimeout(() => setStatus(null), 5000);
      return true;
    } catch (err) {
      setStatus({ type: 'error', message: err.message });
      toast({ title: 'Error', description: err.message, variant: 'destructive' });
      return false;
    }
  }, [load, toast]);

  const resetForm = () => setForm({ ...DEFAULT_FORM });

  const toPayload = () => ({
    ...form,
    Active: form.Active ? 'yes' : 'no',
    Featured: form.Featured ? 'yes' : 'no',
  });

  const handleCreate = async (event) => {
    event.preventDefault();
    setCreating(true);
    await runAction(
      () => cmsAdd(token, tab, toPayload()),
      'Item created.'
    );
    setCreating(false);
    resetForm();
    setEditingId(null);
  };

  const handleToggleActive = async (item) => {
    const nextActive = !(item.Active === 'yes' || item.Active === true);
    setSavingIds(prev => new Set([...prev, item.Id]));
    await runAction(
      () => cmsUpdate(token, tab, item.Id, { Active: nextActive ? 'yes' : 'no' }),
      nextActive ? 'Item activated.' : 'Item deactivated.'
    );
    setSavingIds(prev => {
      const next = new Set(prev);
      next.delete(item.Id);
      return next;
    });
  };

  const handleDelete = async (id) => {
    const item = items.find(i => String(i.Id) === String(id));
    if (!item) return;
    if (!window.confirm(`Delete "${item.Title || item.title || 'this item'}"?`)) return;
    setSavingIds(prev => new Set([...prev, item.Id]));
    await runAction(
      () => cmsDelete(token, tab, item.Id),
      'Item deleted.'
    );
    setSavingIds(prev => {
      const next = new Set(prev);
      next.delete(item.Id);
      return next;
    });
  };

  const handleUpdate = async (event) => {
    event.preventDefault();
    await runAction(
      () => cmsUpdate(token, tab, editingId, toPayload()),
      'Item updated.'
    );
    setEditingId(null);
    resetForm();
  };

  const moveItem = async (id, direction) => {
    const sorted = [...items].sort((a, b) => (parseInt(a.Id, 10) || 0) - (parseInt(b.Id, 10) || 0));
    const idx = sorted.findIndex(i => String(i.Id) === String(id));
    if (idx < 0) return;
    const targetIdx = idx + direction;
    if (targetIdx < 0 || targetIdx >= sorted.length) return;
    const [moved] = sorted.splice(idx, 1);
    sorted.splice(targetIdx, 0, moved);
    const orderedIds = sorted.map(i => i.Id);
    setSavingIds(prev => new Set([...prev, id]));
    await runAction(
      () => cmsReorder(token, tab, orderedIds),
      'Order updated.'
    );
    setSavingIds(prev => {
      const next = new Set(prev);
      next.delete(id);
      return next;
    });
  };

  const Icon = TAB_ICONS[tab] || Plus;
  const label = TAB_LABELS[tab] || tab;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-heading text-2xl font-bold mb-1">{label}</h2>
        <p className="text-sm text-muted-foreground">Add, edit, toggle active/hidden, reorder, or delete {label.toLowerCase()}.</p>
      </div>
      <StatusMessage status={status} />

      <div className="bg-card border border-border rounded-xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 font-semibold">
            <Icon className="w-4 h-4 text-gold" />
            {editingId ? 'Edit Item' : 'Add Item'}
          </div>
          <button
            onClick={() => { setEditingId(null); resetForm(); }}
            disabled={creating}
            className="text-xs text-muted-foreground hover:text-foreground transition-colors"
          >
            {editingId ? 'Cancel' : 'Clear'}
          </button>
        </div>
        <form onSubmit={editingId ? handleUpdate : handleCreate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end">
          {FIELD_CONFIG[tab].map(field => {
            if (field.type === 'checkbox') {
              return (
                <div key={field.key} className="col-span-1 sm:col-span-2 lg:col-span-4 flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={form[field.key]}
                    onChange={e => setForm({ ...form, [field.key]: e.target.checked })}
                    className="w-4 h-4 rounded border-border bg-input text-gold focus:ring-0"
                  />
                  <span className="text-sm font-medium">{field.label}</span>
                </div>
              );
            }
            if (field.type === 'select') {
              return (
                <select
                  key={field.key}
                  required={field.required}
                  value={form[field.key] || ''}
                  onChange={e => setForm({ ...form, [field.key]: e.target.value })}
                  className="h-10 rounded-md border border-input bg-background px-3 text-sm col-span-1 sm:col-span-2 lg:col-span-4"
                >
                  <option value="" disabled>Select {field.label.toLowerCase()}</option>
                  {(field.options || []).map(option => (
                    <option key={option} value={option}>{option}</option>
                  ))}
                </select>
              );
            }
            if (field.multiline) {
              return (
                <textarea
                  key={field.key}
                  rows={2}
                  required={field.required}
                  value={form[field.key] || ''}
                  onChange={e => setForm({ ...form, [field.key]: e.target.value })}
                  placeholder={field.placeholder}
                  className="min-h-10 rounded-md border border-input bg-background px-3 py-2 text-sm col-span-1 sm:col-span-2 lg:col-span-4"
                />
              );
            }
            return (
              <input
                key={field.key}
                type={field.type}
                required={field.required}
                value={form[field.key] || ''}
                onChange={e => setForm({ ...form, [field.key]: e.target.value })}
                placeholder={field.placeholder}
                className="h-10 rounded-md border border-input bg-background px-3 text-sm col-span-1 sm:col-span-2 lg:col-span-4"
              />
            );
          })}
          <button
            type="submit"
            disabled={creating}
            className="px-4 py-2 bg-gold text-white dark:text-navy font-semibold text-sm rounded-md hover:bg-gold/90 transition-colors disabled:opacity-60 col-span-1 sm:col-span-2 lg:col-span-4"
          >
            {creating ? (editingId ? 'Updating…' : 'Creating…') : (editingId ? 'Update Item' : 'Create Item')}
          </button>
        </form>
      </div>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-border">
          <div className="flex items-center gap-2 font-semibold">
            <Copy className="w-4 h-4 text-gold" />
            Items ({items.length})
          </div>
          <button
            onClick={load}
            disabled={loading}
            className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors disabled:opacity-60"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>
        {loading ? (
          <p className="p-6 text-sm text-muted-foreground">Loading items…</p>
        ) : items.length === 0 ? (
          <p className="p-6 text-sm text-muted-foreground">No items found. Add one above.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-muted-foreground">
                  {FIELD_CONFIG[tab].map(f => (
                    <th key={f.key} className="px-4 py-3 font-medium">{f.label}</th>
                  ))}
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {items
                  .slice()
                  .sort((a, b) => {
                    if (tab === 'Courses') {
                      return String(a.Code || a.code || '').localeCompare(String(b.Code || b.code || ''));
                    }
                    return (parseInt(b.Id, 10) || 0) - (parseInt(a.Id, 10) || 0);
                  })
                  .map(item => (
                    <tr key={item.Id} className="border-b border-border/60 last:border-0">
                      {FIELD_CONFIG[tab].map(f => {
                        if (f.key === 'Active') {
                          return (
                            <td key={f.key} className="px-4 py-3 text-center">
                              <button
                                onClick={() => handleToggleActive(item)}
                                disabled={savingIds.has(item.Id)}
                                className={`inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full transition-colors ${
                                  item.Active === 'yes' || item.Active === true
                                    ? 'bg-primary/10 text-foreground border border-primary/20'
                                    : 'bg-muted text-muted-foreground border border-border/60'
                                }`}
                              >
                                {item.Active === 'yes' || item.Active === true ? 'Active' : 'Hidden'}
                              </button>
                            </td>
                          );
                        }
                        return (
                          <td key={f.key} className="px-4 py-3 text-xs text-muted-foreground max-w-48 truncate">
                            {item[f.key] || '—'}
                          </td>
                        );
                      })}
                      <td className="px-6 py-3">
                        <div className="flex items-center justify-end gap-1">
                          {editingId === item.Id ? (
                            <>
                              <button
                                onClick={handleUpdate}
                                disabled={creating}
                                title="Save changes"
                                className="p-1.5 rounded-md bg-gold text-white dark:text-navy hover:bg-gold/90 transition-colors disabled:opacity-60"
                              >
                                <CheckCircle2 className="w-4 h-4" />
                              </button>
                              <button
                                onClick={() => { setEditingId(null); resetForm(); }}
                                title="Cancel"
                                className="p-1.5 rounded-md border border-border text-muted-foreground hover:text-foreground hover:bg-muted transition-colors"
                              >
                                <XIcon className="w-4 h-4" />
                              </button>
                            </>
                          ) : (
                            <>
                              <button
                                onClick={() => {
                                  setEditingId(item.Id);
                                  const formData = {};
                                  FIELD_CONFIG[tab].forEach(f => {
                                    if (f.key === 'Active' || f.key === 'Featured') return;
                                    formData[f.key] = item[f.key] || '';
                                  });
                                  formData.Active = item.Active === 'yes' || item.Active === true;
                                  formData.Featured = item.Featured === 'yes' || item.Featured === true;
                                  setForm(/** @type {any} */ (formData));
                                }}
                                title="Edit item"
                                className="p-1.5 rounded-md border border-border text-muted-foreground hover:text-foreground hover:bg-muted transition-colors"
                              >
                                <Edit2 className="w-4 h-4" />
                              </button>
                              {hasActiveField && (
                                <button
                                  onClick={() => handleToggleActive(item)}
                                  title={item.Active === 'yes' || item.Active === true ? 'Hide item' : 'Show item'}
                                  disabled={savingIds.has(item.Id)}
                                  className={`p-1.5 rounded-md border border-border transition-colors ${
                                    item.Active === 'yes' || item.Active === true ? 'text-destructive hover:bg-destructive/10' : 'text-foreground hover:bg-muted'
                                  }`}
                                >
                                  {item.Active === 'yes' || item.Active === true ? <Ban className="w-4 h-4" /> : <CheckCircle2 className="w-4 h-4" />}
                                </button>
                              )}
                              <button
                                onClick={() => moveItem(item.Id, -1)}
                                disabled={savingIds.has(item.Id)}
                                title="Move up"
                                className="p-1.5 rounded-md border border-border text-muted-foreground hover:text-foreground hover:bg-muted transition-colors disabled:opacity-50"
                              >
                                <ArrowUp className="w-3 h-3" />
                              </button>
                              <button
                                onClick={() => moveItem(item.Id, 1)}
                                disabled={savingIds.has(item.Id)}
                                title="Move down"
                                className="p-1.5 rounded-md border border-border text-muted-foreground hover:text-foreground hover:bg-muted transition-colors disabled:opacity-50"
                              >
                                <ArrowDown className="w-3 h-3" />
                              </button>
                              <button
                                onClick={() => handleDelete(item.Id)}
                                title="Delete item"
                                disabled={savingIds.has(item.Id)}
                                className="p-1.5 rounded-md border border-border text-destructive hover:bg-destructive/10 hover:text-destructive transition-colors disabled:opacity-50"
                              >
                                <Trash2 className="w-4 h-4" />
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

