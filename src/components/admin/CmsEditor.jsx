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
  Software_Tools: 'Software Tools',
  Tutorial_Videos: 'Tutorial Videos',
  Publications: 'Publications',
  Gallery: 'Gallery',
  Training: 'Training Programmes',
  Admin_Apps: 'Admin Apps',
};

const TAB_ICONS = {
  Announcements: Plus,
  Software_Tools: Plus,
  Tutorial_Videos: Plus,
  Publications: Plus,
  Gallery: Plus,
  Training: Plus,
  Admin_Apps: Plus,
};

const DEFAULT_FORM = {
  title: '', content: '', url: '', image: '', category: '',
  journal: '', tag: '', notes: '', publishedat: '',
  active: true, order: '',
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
      return true;
    } catch (err) {
      setStatus({ type: 'error', message: err.message });
      toast({ title: 'Error', description: err.message, variant: 'destructive' });
      return false;
    }
  }, [load, toast]);

  const resetForm = () => setForm({ ...DEFAULT_FORM });

  const handleCreate = async (event) => {
    event.preventDefault();
    setCreating(true);
    await runAction(
      () => cmsAdd(token, tab, { ...form, active: form.active ? 'yes' : 'no' }),
      'Item created.'
    );
    setCreating(false);
    resetForm();
    setEditingId(null);
  };

  const handleToggleActive = async (item) => {
    const nextActive = !(item.active === 'yes' || item.active === true);
    setSavingIds(prev => new Set([...prev, item.id]));
    await runAction(
      () => cmsUpdate(token, tab, item.id, { active: nextActive ? 'yes' : 'no' }),
      nextActive ? 'Item activated.' : 'Item deactivated.'
    );
    setSavingIds(prev => {
      const next = new Set(prev);
      next.delete(item.id);
      return next;
    });
  };

  const handleDelete = async (item) => {
    if (!window.confirm(`Delete "${item.title || item.name || 'this item'}"?`)) return;
    setSavingIds(prev => new Set([...prev, item.id]));
    await runAction(
      () => cmsDelete(token, tab, item.id),
      'Item deleted.'
    );
    setSavingIds(prev => {
      const next = new Set(prev);
      next.delete(item.id);
      return next;
    });
  };

  const handleUpdate = async (event) => {
    event.preventDefault();
    await runAction(
      () => cmsUpdate(token, tab, editingId, { ...form, active: form.active ? 'yes' : 'no' }),
      'Item updated.'
    );
    setEditingId(null);
    resetForm();
  };

  const moveItem = async (id, direction) => {
    const sorted = [...items].sort((a, b) => (parseInt(a.order, 10) || 0) - (parseInt(b.order, 10) || 0));
    const idx = sorted.findIndex(i => i.id === id);
    if (idx < 0) return;
    const targetIdx = idx + direction;
    if (targetIdx < 0 || targetIdx >= sorted.length) return;
    const [moved] = sorted.splice(idx, 1);
    sorted.splice(targetIdx, 0, moved);
    const orderedIds = sorted.map(i => i.id);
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
          <input
            required
            value={form.title}
            onChange={e => setForm({ ...form, title: e.target.value })}
            placeholder="Title / Name"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          />
          <input
            value={form.content}
            onChange={e => setForm({ ...form, content: e.target.value })}
            placeholder="Content / Abstract / Description"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          />
          <input
            value={form.url}
            onChange={e => setForm({ ...form, url: e.target.value })}
            placeholder="URL / Download Link / Video URL (optional)"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          />
          <input
            value={form.category}
            onChange={e => setForm({ ...form, category: e.target.value })}
            placeholder="Category / Research Area (optional)"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          />
          {tab === 'Publications' && (
            <>
              <input
                value={form.journal}
                onChange={e => setForm({ ...form, journal: e.target.value })}
                placeholder="Journal Name (optional)"
                className="h-10 rounded-md border border-input bg-background px-3 text-sm col-span-1 sm:col-span-2 lg:col-span-4"
              />
              <input
                value={form.tag}
                onChange={e => setForm({ ...form, tag: e.target.value })}
                placeholder="Tag / Area (optional)"
                className="h-10 rounded-md border border-input bg-background px-3 text-sm col-span-1 sm:col-span-2 lg:col-span-4"
              />
            </>
          )}
          {tab === 'Announcements' && (
            <>
              <input
                type="text"
                value={form.publishedat}
                onChange={e => setForm({ ...form, publishedat: e.target.value })}
                placeholder="Published Date e.g. 2025-06-01 (optional)"
                className="h-10 rounded-md border border-input bg-background px-3 text-sm col-span-1 sm:col-span-2 lg:col-span-4"
              />
            </>
          )}
          <input
            value={form.notes}
            onChange={e => setForm({ ...form, notes: e.target.value })}
            placeholder="Authors / Features / Subcategory / Duration / Roles / Notes (optional)"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm col-span-1 sm:col-span-2 lg:col-span-4"
          />
          <input
            value={form.image}
            onChange={e => setForm({ ...form, image: e.target.value })}
            placeholder="Image URL / Video URL (optional)"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm col-span-1 sm:col-span-2 lg:col-span-4"
          />
          <div className="col-span-1 sm:col-span-2 lg:col-span-4 flex items-center gap-2">
            <input
              type="checkbox"
              checked={form.active}
              onChange={e => setForm({ ...form, active: e.target.checked })}
              className="w-4 h-4 rounded border-border bg-input text-gold focus:ring-0"
            />
            <span className="text-sm font-medium">Active / Visible</span>
          </div>
          <input
            type="number"
            value={form.order}
            onChange={e => setForm({ ...form, order: e.target.value })}
            placeholder="Order"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm w-24"
          />
          <button
            type="submit"
            disabled={creating}
            className="px-4 py-2 bg-gold text-navy font-semibold text-sm rounded-lg hover:bg-gold/90 transition-colors disabled:opacity-60"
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
                  <th className="px-6 py-3 font-medium">Title</th>
                  <th className="px-4 py-3 font-medium">Content</th>
                  <th className="px-4 py-3 font-medium">Category</th>
                  <th className="px-4 py-3 font-medium text-center">Active</th>
                  <th className="px-4 py-3 font-medium text-center">Order</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {items
                  .slice()
                  .sort((a, b) => (parseInt(a.order, 10) || 0) - (parseInt(b.order, 10) || 0))
                  .map(item => (
                    <tr key={item.id} className="border-b border-border/60 last:border-0">
                      <td className="px-6 py-3 font-medium max-w-48 truncate">{item.title || item.name || '(untitled)'}</td>
                      <td className="px-4 py-3 text-xs text-muted-foreground max-w-64 truncate">{item.content || item.description || '—'}</td>
                      <td className="px-4 py-3 text-xs text-muted-foreground max-w-32 truncate capitalize">{item.category || '—'}</td>
                      <td className="px-4 py-3 text-center">
                        <button
                          onClick={() => handleToggleActive(item)}
                          disabled={savingIds.has(item.id)}
                          className={`inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full transition-colors ${
                            item.active === 'yes' || item.active === true
                              ? 'bg-primary/10 text-foreground border border-primary/20'
                              : 'bg-muted text-muted-foreground border border-border/60'
                          }`}
                        >
                          {item.active === 'yes' || item.active === true ? 'Active' : 'Hidden'}
                        </button>
                      </td>
                      <td className="px-4 py-3 text-center text-xs font-mono text-muted-foreground">
                        {item.order || '—'}
                      </td>
                      <td className="px-6 py-3">
                        <div className="flex items-center justify-end gap-1">
                          {editingId === item.id ? (
                            <>
                              <button
                                onClick={handleUpdate}
                                disabled={creating}
                                title="Save changes"
                                className="p-1.5 rounded-md bg-gold text-navy hover:bg-gold/90 transition-colors disabled:opacity-60"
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
                                  setEditingId(item.id);
                                  setForm({
                                    title: item.title || item.name || '',
                                    content: item.content || item.description || '',
                                    url: item.url || '',
                                    image: item.image || '',
                                    category: item.category || '',
                                    journal: item.journal || '',
                                    tag: item.tag || '',
                                    notes: item.notes || '',
                                    publishedat: item.publishedat || '',
                                    active: item.active === 'yes' || item.active === true,
                                    order: item.order || '',
                                  });
                                }}
                                title="Edit item"
                                className="p-1.5 rounded-md border border-border text-muted-foreground hover:text-foreground hover:bg-muted transition-colors"
                              >
                                <Edit2 className="w-4 h-4" />
                              </button>
                              <button
                                onClick={() => handleToggleActive(item)}
                                title={item.active === 'yes' || item.active === true ? 'Hide item' : 'Show item'}
                                disabled={savingIds.has(item.id)}
                                className={`p-1.5 rounded-md border border-border transition-colors ${
                                  item.active === 'yes' || item.active === true ? 'text-destructive hover:bg-destructive/10' : 'text-foreground hover:bg-muted'
                                }`}
                              >
                                {item.active === 'yes' || item.active === true ? <Ban className="w-4 h-4" /> : <CheckCircle2 className="w-4 h-4" />}
                              </button>
                              <button
                                onClick={() => moveItem(item.id, -1)}
                                disabled={savingIds.has(item.id)}
                                title="Move up"
                                className="p-1.5 rounded-md border border-border text-muted-foreground hover:text-foreground hover:bg-muted transition-colors disabled:opacity-50"
                              >
                                <ArrowUp className="w-3 h-3" />
                              </button>
                              <button
                                onClick={() => moveItem(item.id, 1)}
                                disabled={savingIds.has(item.id)}
                                title="Move down"
                                className="p-1.5 rounded-md border border-border text-muted-foreground hover:text-foreground hover:bg-muted transition-colors disabled:opacity-50"
                              >
                                <ArrowDown className="w-3 h-3" />
                              </button>
                              <button
                                onClick={() => handleDelete(item)}
                                title="Delete item"
                                disabled={savingIds.has(item.id)}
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
