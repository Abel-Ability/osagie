import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Lock, LogOut, ExternalLink, X, ShieldCheck, BarChart3, Users, KeyRound,
  UserPlus, RefreshCw, Ban, CheckCircle2, Loader2, Mail, Monitor, Play,
  BookOpen, Image, GraduationCap, Layout, Award, Briefcase, Eye, EyeOff, CalendarDays, Inbox,
} from 'lucide-react';
import { ADMIN_APPS, adminEmbedUrl } from '@/lib/admin-config';
import {
  verifyAdmin,
  listAdminUsers,
  addAdminUser,
  setAdminUserActive,
  resetAdminUserPassword,
  revokeAdminUserSessions,
  changeAdminPassword,
  getVisitStats,
  listServiceRequests,
  updateServiceRequestStatus,
} from '@/lib/admin-auth';
import { useAdminAuth } from '@/context/AdminAuthContext';
import { fetchCmsAdminApps } from '@/lib/cms-client';
import SectionHeading from '@/components/shared/SectionHeading';
import CmsEditor from '@/components/admin/CmsEditor';
import SiteContentEditor from '@/components/admin/SiteContentEditor';
import { useScrollReveal } from '@/hooks/useScrollReveal';

function PasswordInput({ className = '', ...props }) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="relative">
      <input
        {...props}
        type={visible ? 'text' : 'password'}
        className={`${className} pr-11`}
      />
      <button
        type="button"
        onClick={() => setVisible(v => !v)}
        aria-label={visible ? 'Hide password' : 'Show password'}
        title={visible ? 'Hide password' : 'Show password'}
        className="absolute inset-y-0 right-0 flex w-10 cursor-pointer items-center justify-center text-muted-foreground hover:text-foreground"
      >
        {visible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
      </button>
    </div>
  );
}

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

function LoginForm({ onSuccess }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async event => {
    event.preventDefault();
    setError('');
    setLoading(true);
    try {
      const session = await verifyAdmin(username, password);
      if (!session?.token || session.success === false) {
        setError(session?.message || 'Invalid username or password.');
        return;
      }
      setPassword('');
      setUsername('');
      onSuccess(session);
    } catch (err) {
      setError(err.message || 'Could not verify credentials. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[calc(100dvh-4rem)] flex items-center justify-center px-4 py-12 sm:py-20">
      <div className="w-full max-w-md bg-card border border-border rounded-xl shadow-xl overflow-hidden">
        <div className="bg-navy px-6 sm:px-8 py-6 sm:py-8 text-center">
          <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-gold/15 border border-gold/40 flex items-center justify-center">
            <Lock className="w-6 h-6 text-gold" />
          </div>
          <h1 className="font-heading text-2xl font-bold text-white">Admin Access</h1>
          <p className="text-sm text-white/70 mt-1">Dr. Abel U. Osagie — Portfolio</p>
        </div>

        <form onSubmit={handleSubmit} className="p-6 sm:p-8 space-y-5">
          {error && (
            <div className="rounded-md border border-destructive/40 bg-destructive/10 text-destructive text-sm px-3 py-2" role="alert">
              {error}
            </div>
          )}
          <div className="space-y-2">
            <label htmlFor="admin-username" className="text-sm font-medium text-foreground">Username</label>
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
            <label htmlFor="admin-password" className="text-sm font-medium text-foreground">Password</label>
            <PasswordInput
              id="admin-password"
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
            className="w-full h-11 rounded-lg bg-gold text-white dark:text-navy font-semibold hover:bg-gold/90 transition-colors disabled:opacity-60"
          >
            {loading ? 'Signing in…' : 'Sign In'}
          </button>
          <p className="text-xs text-muted-foreground text-center leading-relaxed">
            Access is restricted to authorised administrators and coordinators.
          </p>
        </form>
      </div>
    </div>
  );
}

function UserManagement({ token }) {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState(null);
  const [form, setForm] = useState({ username: '', password: '', role: 'coordinator', notes: '' });
  const [creating, setCreating] = useState(false);
  const [resetTarget, setResetTarget] = useState(null);
  const [resetPassword, setResetPassword] = useState('');
  const [resetConfirm, setResetConfirm] = useState('');
  const [resetSaving, setResetSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await listAdminUsers(token);
      if (data?.success) setUsers(data.users || []);
      else setStatus({ type: 'error', message: data?.message || 'Could not load users.' });
    } catch (err) {
      setStatus({ type: 'error', message: err.message });
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => { load(); }, [load]);

  const runAction = async (fn, successMessage) => {
    setStatus(null);
    try {
      const data = await fn();
      if (!data?.success) {
        setStatus({ type: 'error', message: data?.message || 'Action failed.' });
        setTimeout(() => setStatus(null), 5000);
        return;
      }
      setStatus({ type: 'success', message: successMessage || data.message || 'Done.' });
      await load();
      setTimeout(() => setStatus(null), 5000);
    } catch (err) {
      setStatus({ type: 'error', message: err.message });
      setTimeout(() => setStatus(null), 5000);
    }
  };

  const handleCreate = async event => {
    event.preventDefault();
    setCreating(true);
    await runAction(
      () => addAdminUser(token, form),
      'User created.'
    );
    setCreating(false);
    setForm({ username: '', password: '', role: 'coordinator', notes: '' });
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-heading text-2xl font-bold mb-1">User Management</h2>
        <p className="text-sm text-muted-foreground">Create and manage administrator and coordinator accounts.</p>
      </div>
      <StatusMessage status={status} />

      <form onSubmit={handleCreate} className="bg-card border border-border rounded-xl p-6 space-y-4">
        <div className="flex items-center gap-2 font-semibold">
          <UserPlus className="w-4 h-4 text-gold" />
          Add User
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <input
            type="text"
            required
            value={form.username}
            onChange={event => setForm({ ...form, username: event.target.value })}
            placeholder="Username"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          />
          <PasswordInput
            required
            minLength={8}
            value={form.password}
            onChange={event => setForm({ ...form, password: event.target.value })}
            placeholder="Password (min 8)"
            className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
          />
          <select
            value={form.role}
            onChange={event => setForm({ ...form, role: event.target.value })}
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          >
            <option value="coordinator">Coordinator</option>
            <option value="admin">Admin</option>
          </select>
          <input
            type="text"
            value={form.notes}
            onChange={event => setForm({ ...form, notes: event.target.value })}
            placeholder="Notes (optional)"
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={creating}
          className="px-5 py-2 bg-gold text-white dark:text-navy font-semibold text-sm rounded-lg hover:bg-gold/90 transition-colors disabled:opacity-60"
        >
          {creating ? 'Creating…' : 'Create User'}
        </button>
      </form>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-border">
          <div className="flex items-center gap-2 font-semibold">
            <Users className="w-4 h-4 text-gold" />
            Accounts
          </div>
          <button
            onClick={load}
            className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>
        {loading ? (
          <p className="p-6 text-sm text-muted-foreground">Loading users…</p>
        ) : users.length === 0 ? (
          <p className="p-6 text-sm text-muted-foreground">No users found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-muted-foreground">
                  <th className="px-6 py-3 font-medium">Username</th>
                  <th className="px-4 py-3 font-medium">Role</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Last Login</th>
                  <th className="px-4 py-3 font-medium">Notes</th>
                  <th className="px-6 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map(user => (
                  <tr key={user.username} className="border-b border-border/60 last:border-0">
                    <td className="px-6 py-3 font-medium">{user.username}</td>
                    <td className="px-4 py-3 capitalize">{user.role.replace('_', ' ')}</td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full ${
                        user.active === 'yes' ? 'bg-primary/10 text-foreground' : 'bg-muted text-muted-foreground'
                      }`}>
                        {user.active === 'yes' ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">{user.lastLogin || '—'}</td>
                    <td className="px-4 py-3 text-xs text-muted-foreground max-w-48 truncate">{user.notes || '—'}</td>
                    <td className="px-6 py-3">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          title={user.active === 'yes' ? 'Deactivate user' : 'Activate user'}
                          onClick={() => runAction(() => setAdminUserActive(token, user.username, user.active !== 'yes'))}
                          className="p-1.5 rounded-md border border-border hover:bg-muted transition-colors"
                        >
                          {user.active === 'yes' ? <Ban className="w-4 h-4" /> : <CheckCircle2 className="w-4 h-4" />}
                        </button>
                        <button
                          title="Reset password"
                          onClick={() => {
                            setResetTarget(user.username);
                            setResetPassword('');
                            setResetConfirm('');
                          }}
                          className="p-1.5 rounded-md border border-border hover:bg-muted transition-colors"
                        >
                          <KeyRound className="w-4 h-4" />
                        </button>
                        <button
                          title="Revoke sessions"
                          onClick={() => runAction(() => revokeAdminUserSessions(token, user.username))}
                          className="p-1.5 rounded-md border border-border hover:bg-muted transition-colors"
                        >
                          <RefreshCw className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {resetTarget && (
        <div
          className="fixed inset-0 z-[100] bg-black/60 flex items-center justify-center p-4"
          onClick={() => !resetSaving && setResetTarget(null)}
        >
          <div
            className="w-full max-w-md bg-card border border-border rounded-xl shadow-2xl overflow-hidden"
            onClick={event => event.stopPropagation()}
          >
            <div className="flex items-center justify-between px-5 py-3 bg-navy">
              <h3 className="font-heading text-base font-semibold text-gold">
                Reset Password: {resetTarget}
              </h3>
              <button
                type="button"
                onClick={() => setResetTarget(null)}
                disabled={resetSaving}
                className="p-1.5 rounded-md text-white/80 hover:text-white hover:bg-white/10 transition-colors"
                aria-label="Close"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <form
              className="p-5 space-y-4"
              onSubmit={async event => {
                event.preventDefault();
                if (resetPassword !== resetConfirm) {
                  setStatus({ type: 'error', message: 'New passwords do not match.' });
                  return;
                }
                setResetSaving(true);
                await runAction(
                  () => resetAdminUserPassword(token, resetTarget, resetPassword),
                  `Password reset for ${resetTarget}.`
                );
                setResetSaving(false);
                setResetTarget(null);
                setResetPassword('');
                setResetConfirm('');
              }}
            >
              <PasswordInput
                required
                minLength={8}
                value={resetPassword}
                onChange={event => setResetPassword(event.target.value)}
                placeholder="New password (min 8)"
                autoComplete="new-password"
                className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
              />
              <PasswordInput
                required
                minLength={8}
                value={resetConfirm}
                onChange={event => setResetConfirm(event.target.value)}
                placeholder="Confirm new password"
                autoComplete="new-password"
                className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
              />
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setResetTarget(null)}
                  disabled={resetSaving}
                  className="px-4 py-2 rounded-lg border border-border text-sm font-medium hover:bg-muted transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={resetSaving}
                  className="px-4 py-2 bg-gold text-white dark:text-navy font-semibold text-sm rounded-lg hover:bg-gold/90 transition-colors disabled:opacity-60"
                >
                  {resetSaving ? 'Resetting…' : 'Reset Password'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

function ChangePassword({ token, onChanged }) {
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [status, setStatus] = useState(null);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async event => {
    event.preventDefault();
    setStatus(null);
    if (newPassword !== confirm) {
      setStatus({ type: 'error', message: 'New passwords do not match.' });
      return;
    }
    setSaving(true);
    try {
      const data = await changeAdminPassword(token, currentPassword, newPassword);
      if (!data?.success) {
        setStatus({ type: 'error', message: data?.message || 'Could not update password.' });
        return;
      }
      setCurrentPassword('');
      setNewPassword('');
      setConfirm('');
      setStatus({ type: 'success', message: data.message || 'Password updated. Please sign in again.' });
      onChanged();
    } catch (err) {
      setStatus({ type: 'error', message: err.message });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-lg space-y-6">
      <div>
        <h2 className="font-heading text-2xl font-bold mb-1">Change Password</h2>
        <p className="text-sm text-muted-foreground">All your other sessions will be signed out.</p>
      </div>
      <StatusMessage status={status} />
      <form onSubmit={handleSubmit} className="bg-card border border-border rounded-xl p-6 space-y-4">
        <PasswordInput
          required
          value={currentPassword}
          onChange={event => setCurrentPassword(event.target.value)}
          placeholder="Current password"
          autoComplete="current-password"
          className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
        />
        <PasswordInput
          required
          minLength={8}
          value={newPassword}
          onChange={event => setNewPassword(event.target.value)}
          placeholder="New password (min 8)"
          autoComplete="new-password"
          className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
        />
        <PasswordInput
          required
          minLength={8}
          value={confirm}
          onChange={event => setConfirm(event.target.value)}
          placeholder="Confirm new password"
          autoComplete="new-password"
          className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
        />
        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2 bg-gold text-white dark:text-navy font-semibold text-sm rounded-lg hover:bg-gold/90 transition-colors disabled:opacity-60"
        >
          {saving ? 'Updating…' : 'Update Password'}
        </button>
      </form>
    </div>
  );
}

function VisitStats({ token }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await getVisitStats(token);
      if (!data?.success) {
        setError(data?.message || 'Could not load visit stats.');
        return;
      }
      setStats(data);
    } catch (err) {
      setError(err.message || 'Could not load visit stats.');
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => { load(); }, [load]);

  const cards = [
    { label: 'Total visits', value: stats?.total ?? 0 },
    { label: 'Today', value: stats?.today ?? 0 },
    { label: 'Last 7 days', value: stats?.week ?? 0 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
        <div>
          <h2 className="font-heading text-2xl font-bold mb-1">Website Visits</h2>
          <p className="text-sm text-muted-foreground">
            Counts one visit per browser session on public pages. Admin pages are not counted.
          </p>
        </div>
        <button
          onClick={load}
          disabled={loading}
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors disabled:opacity-60"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 text-destructive text-sm px-3 py-2">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {cards.map(card => (
          <div key={card.label} className="bg-card border border-border rounded-xl p-6">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Eye className="w-4 h-4 text-gold" />
              {card.label}
            </div>
            <p className="mt-2 font-heading text-3xl font-bold text-foreground">
              {loading && !stats ? '—' : Number(card.value).toLocaleString()}
            </p>
          </div>
        ))}
      </div>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="flex items-center gap-2 px-6 py-4 border-b border-border font-semibold">
          <CalendarDays className="w-4 h-4 text-gold" />
          Last 7 Days
        </div>
        {loading && !stats ? (
          <p className="p-6 text-sm text-muted-foreground">Loading visits…</p>
        ) : !stats?.days?.length ? (
          <p className="p-6 text-sm text-muted-foreground">No visits counted yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-muted-foreground">
                  <th className="px-6 py-3 font-medium">Date</th>
                  <th className="px-6 py-3 font-medium text-right">Visits</th>
                </tr>
              </thead>
              <tbody>
                {stats.days.map(day => (
                  <tr key={day.date} className="border-b border-border/60 last:border-0">
                    <td className="px-6 py-3">{day.date}</td>
                    <td className="px-6 py-3 text-right font-medium">{Number(day.visits).toLocaleString()}</td>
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

const REQUEST_STATUSES = ['New', 'In progress', 'Done'];

function ServiceRequests({ token }) {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [savingId, setSavingId] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await listServiceRequests(token);
      if (!data?.success) {
        setError(data?.message || 'Could not load requests.');
        return;
      }
      setRequests(data.requests || []);
    } catch (err) {
      setError(err.message || 'Could not load requests.');
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => { load(); }, [load]);

  const changeStatus = async (id, status) => {
    setSavingId(id);
    setError('');
    try {
      const data = await updateServiceRequestStatus(token, id, status);
      if (!data?.success) {
        setError(data?.message || 'Could not update status.');
        return;
      }
      setRequests(prev => prev.map(r => (String(r.id) === String(id) ? { ...r, status } : r)));
    } catch (err) {
      setError(err.message || 'Could not update status.');
    } finally {
      setSavingId(null);
    }
  };

  const newCount = requests.filter(r => r.status === 'New').length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
        <div>
          <h2 className="font-heading text-2xl font-bold mb-1">Service Requests</h2>
          <p className="text-sm text-muted-foreground">
            Requests sent from the website form. {newCount} new.
          </p>
        </div>
        <button
          onClick={load}
          disabled={loading}
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors disabled:opacity-60"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 text-destructive text-sm px-3 py-2">
          {error}
        </div>
      )}

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="flex items-center gap-2 px-6 py-4 border-b border-border font-semibold">
          <Inbox className="w-4 h-4 text-gold" />
          Requests
        </div>
        {loading && requests.length === 0 ? (
          <p className="p-6 text-sm text-muted-foreground">Loading requests…</p>
        ) : requests.length === 0 ? (
          <p className="p-6 text-sm text-muted-foreground">No requests yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-muted-foreground">
                  <th className="px-4 py-3 font-medium">Date</th>
                  <th className="px-4 py-3 font-medium">Type</th>
                  <th className="px-4 py-3 font-medium">Name</th>
                  <th className="px-4 py-3 font-medium">Contact</th>
                  <th className="px-4 py-3 font-medium">Service / Details</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                </tr>
              </thead>
              <tbody>
                {requests.map(req => (
                  <tr key={req.id} className="border-b border-border/60 last:border-0 align-top">
                    <td className="px-4 py-3 whitespace-nowrap text-muted-foreground">{req.date}</td>
                    <td className="px-4 py-3 whitespace-nowrap">{req.type}</td>
                    <td className="px-4 py-3 font-medium">{req.name}</td>
                    <td className="px-4 py-3">
                      {req.email && (
                        <a href={`mailto:${req.email}`} className="block text-gold hover:underline break-all">{req.email}</a>
                      )}
                      {req.phone && (
                        <a href={`https://wa.me/${req.phone.replace(/\D/g, '')}`} target="_blank" rel="noopener noreferrer" className="block text-muted-foreground hover:text-foreground break-all">{req.phone}</a>
                      )}
                    </td>
                    <td className="px-4 py-3 min-w-[220px]">
                      {req.service && <p className="font-medium">{req.service}</p>}
                      <p className="text-muted-foreground whitespace-pre-line break-words">{req.details}</p>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <select
                        value={req.status}
                        onChange={e => changeStatus(req.id, e.target.value)}
                        disabled={savingId === req.id}
                        aria-label={`Status for request from ${req.name}`}
                        className="rounded-lg border border-border bg-background px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold/50 disabled:opacity-60"
                      >
                        {REQUEST_STATUSES.map(status => (
                          <option key={status} value={status}>{status}</option>
                        ))}
                      </select>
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

function AdminAppCard({ app, delay, openModal }) {
  const { ref, isVisible } = useScrollReveal(0.15, delay);
  return (
    <div
      ref={ref}
      className={`bg-card border border-border rounded-lg p-3 flex flex-col hover:border-gold/40 hover:shadow-md transition-all duration-300 ${
        isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'
      }`}
    >
      <div className="w-8 h-8 rounded bg-gold/10 border border-gold/30 flex items-center justify-center mb-2">
        <BarChart3 className="w-4 h-4 text-gold" />
      </div>
      <h3 className="text-display-sm font-semibold mb-1">{app.name}</h3>
      <p className="text-xs text-muted-foreground mb-3 flex-1">{app.description}</p>
      <div className="flex items-center gap-1 mt-auto">
        <button
          onClick={() => openModal(app)}
          className="flex-1 px-3 py-1.5 bg-gold text-white dark:text-navy font-semibold text-xs rounded hover:bg-gold/90 transition-colors"
        >
          Open Dashboard
        </button>
        <a
          href={app.url}
          target="_blank"
          rel="noopener noreferrer"
          className="p-1.5 rounded border border-border hover:bg-muted transition-colors"
          aria-label={`Open ${app.name} in a new tab`}
        >
          <ExternalLink className="w-3 h-3" />
        </a>
      </div>
    </div>
  );
}

export default function Admin() {
  const { session, isAdmin, isAuthenticated, login, logout } = useAdminAuth();
  const [tab, setTab] = useState('apps');
  const [activeApp, setActiveApp] = useState(null);
  const [appLoading, setAppLoading] = useState(true);
  const [apps, setApps] = useState(ADMIN_APPS);
  const iframeRef = useRef(null);

  useEffect(() => {
    let active = true;
    fetchCmsAdminApps().then(list => {
      if (active && list.length > 0) setApps(list);
    });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!activeApp) return;
    const onKeyDown = event => {
      if (event.key === 'Escape') closeModal();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [activeApp]);

  useEffect(() => () => { document.body.style.overflow = ''; }, []);

  const openModal = app => {
    setAppLoading(true);
    setActiveApp(app);
    document.body.style.overflow = 'hidden';
  };

  const closeModal = () => {
    setActiveApp(null);
    document.body.style.overflow = '';
    if (iframeRef.current) iframeRef.current.src = 'about:blank';
  };

  if (!isAuthenticated) return <LoginForm onSuccess={login} />;

  const visibleApps = apps
    .filter(app => !app.roles || app.roles.length === 0 || app.roles.includes(session.role))
    .sort((a, b) => a.name.localeCompare(b.name));
  const cmsTabs = [
    { id: 'announcements', label: 'Announcements', icon: Mail, tab: 'Announcements' },
    { id: 'software', label: 'Software Cards', icon: Monitor, tab: 'Software' },
    { id: 'course-participation', label: 'Course Participation', icon: Monitor, tab: 'Course_Participation' },
    { id: 'courses', label: 'Courses', icon: GraduationCap, tab: 'Courses' },
    { id: 'tutorial-videos', label: 'Tutorial Videos', icon: Play, tab: 'Tutorial_Videos' },
    { id: 'publications', label: 'Publications', icon: BookOpen, tab: 'Publications' },
    { id: 'gallery', label: 'Gallery', icon: Image, tab: 'Gallery' },
    { id: 'training', label: 'Training', icon: GraduationCap, tab: 'Training' },
    { id: 'admin-apps', label: 'Admin Apps CMS', icon: BarChart3, tab: 'Admin_Apps' },
    { id: 'site-content', label: 'Site Content', icon: Layout, tab: 'Site_Content' },
    { id: 'services', label: 'Service Cards', icon: Briefcase, tab: 'Services' },
    { id: 'about-qualifications', label: 'Qualifications', icon: GraduationCap, tab: 'About_Qualifications' },
    { id: 'about-interests', label: 'Research Interests', icon: BookOpen, tab: 'About_Interests' },
    { id: 'about-associations', label: 'Associations', icon: Award, tab: 'About_Associations' },
  ];
  const tabs = [
    { id: 'apps', label: 'Admin Apps', icon: BarChart3 },
    ...(isAdmin ? [{ id: 'requests', label: 'Requests', icon: Inbox }] : []),
    ...(isAdmin ? [{ id: 'visits', label: 'Visits', icon: Eye }] : []),
    ...(isAdmin ? [{ id: 'users', label: 'User Management', icon: Users }] : []),
    ...(isAdmin ? cmsTabs : []),
    { id: 'password', label: 'Change Password', icon: KeyRound },
  ];

  return (
    <div className="py-8 sm:py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-8">
          <div>
            <SectionHeading
              title={isAdmin ? 'Admin Dashboard' : 'Coordinator Dashboard'}
              subtitle="Restricted deployment links for authorised users."
              align="left"
            />
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-1.5 text-sm text-muted-foreground">
              <ShieldCheck className="w-4 h-4 text-gold" />
              {session.username} <span className="capitalize">({session.role})</span>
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

        <div className="flex flex-wrap gap-2 mb-8 border-b border-border pb-3">
          {tabs.map(item => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  tab === item.id ? 'bg-gold text-white dark:text-navy' : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                }`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </button>
            );
          })}
        </div>

        {tab === 'apps' && (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
            {visibleApps.map((app, idx) => (
              <AdminAppCard key={app.id} app={app} delay={idx * 60} openModal={openModal} />
            ))}
          </div>
        )}

        {tab === 'requests' && isAdmin && (
          <ServiceRequests token={session.token} />
        )}

        {tab === 'visits' && isAdmin && (
          <VisitStats token={session.token} />
        )}

        {tab === 'users' && isAdmin && (
          <UserManagement token={session.token} />
        )}

        {tab === 'password' && (
          <ChangePassword token={session.token} onChanged={logout} />
        )}

        {isAdmin && tab === 'site-content' && (
          <SiteContentEditor token={session.token} />
        )}

        {isAdmin && cmsTabs.some(t => t.id === tab) && tab !== 'site-content' && (
          <CmsEditor key={tab} token={session.token} tab={cmsTabs.find(t => t.id === tab).tab} />
        )}
      </div>

      {activeApp && (
        <div className="fixed inset-0 z-[100] bg-black/70 flex items-center justify-center p-4" onClick={closeModal}>
          <div
            className="w-full h-full max-w-7xl max-h-[92dvh] bg-card border border-border rounded-xl overflow-hidden flex flex-col"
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
            <div className="relative flex-1 w-full">
              {appLoading && (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-card text-muted-foreground text-sm">
                  <Loader2 className="w-6 h-6 text-gold animate-spin" />
                  <span>Loading dashboard…</span>
                </div>
              )}
              <iframe
                ref={iframeRef}
                src={adminEmbedUrl(activeApp.url)}
                onLoad={() => setAppLoading(false)}
                className="w-full h-full border-0"
                title={`${activeApp.name} Dashboard`}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

