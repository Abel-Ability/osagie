import React, { createContext, useContext, useState, useCallback } from 'react';
import { createAdminSession, getAdminSession, clearAdminSession } from '@/lib/admin-auth';

const AdminAuthContext = createContext(null);

export function AdminAuthProvider({ children }) {
  const [session, setSession] = useState(() => getAdminSession());

  const login = useCallback(() => {
    const next = createAdminSession();
    setSession(next);
    return next;
  }, []);

  const logout = useCallback(() => {
    clearAdminSession();
    setSession(null);
  }, []);

  return (
    <AdminAuthContext.Provider value={{ session, isAdmin: Boolean(session), login, logout }}>
      {children}
    </AdminAuthContext.Provider>
  );
}

export function useAdminAuth() {
  const context = useContext(AdminAuthContext);
  if (!context) throw new Error('useAdminAuth must be used within AdminAuthProvider');
  return context;
}
