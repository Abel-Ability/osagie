import React, { createContext, useContext, useState, useCallback, useEffect } from 'react';
import {
  getAdminSession,
  clearAdminSession,
  validateSession,
  logoutAdmin,
} from '@/lib/admin-auth';
import { ADMIN_SESSION_KEY } from '@/lib/admin-config';

const AdminAuthContext = createContext(null);

export function AdminAuthProvider({ children }) {
  const [session, setSession] = useState(() => getAdminSession());

  useEffect(() => {
    if (!session?.token) return;
    let active = true;
    validateSession(session.token)
      .then(data => {
        if (!active) return;
        if (!data?.success) {
          clearAdminSession();
          setSession(null);
        } else {
          setSession(prev => {
            if (!prev || data.role === prev.role) return prev;
            const next = { ...prev, role: data.role };
            try {
              sessionStorage.setItem(ADMIN_SESSION_KEY, JSON.stringify(next));
            } catch {}
            return next;
          });
        }
      })
      .catch(() => {});
    return () => { active = false; };
  }, [session?.token]);

  const login = useCallback(userSession => {
    setSession(userSession);
  }, []);

  const logout = useCallback(() => {
    logoutAdmin(session?.token);
    setSession(null);
  }, [session?.token]);

  return (
    <AdminAuthContext.Provider
      value={{ session, isAdmin: session?.role === 'admin', isAuthenticated: Boolean(session?.token), login, logout }}
    >
      {children}
    </AdminAuthContext.Provider>
  );
}

export function useAdminAuth() {
  const context = useContext(AdminAuthContext);
  if (!context) throw new Error('useAdminAuth must be used within AdminAuthProvider');
  return context;
}
