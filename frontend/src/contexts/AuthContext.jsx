import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authService } from '../services/authService';
import { setStoredToken } from '../services/httpClient';
import { useToast } from './ToastContext';

const SESSION_KEY = 'bc_auth_session_v1';
const AuthContext = createContext(null);

function readSavedSession() {
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed?.user || !parsed?.access_token) return null;
    if (parsed.expires_at && Date.now() >= parsed.expires_at) {
      localStorage.removeItem(SESSION_KEY);
      setStoredToken(null);
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const { showToast } = useToast();
  const [session, setSession] = useState(() => readSavedSession());

  const persistSession = useCallback((nextSession) => {
    setSession(nextSession);
    try {
      if (nextSession) {
        localStorage.setItem(SESSION_KEY, JSON.stringify(nextSession));
        setStoredToken(nextSession.access_token);
      } else {
        localStorage.removeItem(SESSION_KEY);
        setStoredToken(null);
      }
    } catch {
      // ignore storage quota errors
    }
  }, []);

  const logout = useCallback(
    (reason) => {
      persistSession(null);
      if (reason) {
        showToast('Phiên làm việc kết thúc', reason, 'warning');
      }
    },
    [persistSession, showToast]
  );

  // Tự động hết hạn phiên khi chạm mốc JWT 30 phút & lắng nghe mã 401 từ httpClient
  useEffect(() => {
    const handleUnauthorized = (event) => {
      logout(event.detail || 'Phiên đăng nhập 30 phút đã hết hạn. Vui lòng đăng nhập lại.');
    };
    window.addEventListener('bc:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('bc:unauthorized', handleUnauthorized);
  }, [logout]);

  useEffect(() => {
    if (!session?.expires_at) return undefined;
    const remainingMs = session.expires_at - Date.now();
    if (remainingMs <= 0) {
      logout('Phiên đăng nhập 30 phút đã hết hạn. Vui lòng đăng nhập lại.');
      return undefined;
    }
    const timer = window.setTimeout(() => {
      logout('Phiên đăng nhập 30 phút đã hết hạn. Vui lòng đăng nhập lại.');
    }, remainingMs);
    return () => window.clearTimeout(timer);
  }, [session?.expires_at, logout]);

  const login = useCallback(
    async (credentials) => {
      const result = await authService.login(credentials);
      persistSession(result);
      return result;
    },
    [persistSession]
  );

  const register = useCallback(
    (payload) => authService.register(payload),
    []
  );

  const updateProfile = useCallback(
    async (payload) => {
      if (!session?.user) throw new Error('Chưa đăng nhập.');
      const updatedUser = await authService.updateProfile(session.user.id, payload);
      const next = { ...session, user: updatedUser };
      persistSession(next);
      return updatedUser;
    },
    [session, persistSession]
  );

  const changePassword = useCallback(
    async (payload) => {
      if (!session?.user) throw new Error('Chưa đăng nhập.');
      const result = await authService.changePassword(session.user.id, payload);
      if (result.access_token && Number.isFinite(result.expires_in)) {
        persistSession({
          ...session,
          access_token: result.access_token,
          expires_at: Date.now() + result.expires_in * 1000,
        });
      }
      return result;
    },
    [session, persistSession]
  );

  return (
    <AuthContext.Provider
      value={{
        user: session?.user || null,
        expiresAt: session?.expires_at || null,
        isAuthenticated: Boolean(session?.user),
        login,
        register,
        logout,
        updateProfile,
        changePassword,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth phải được dùng bên trong AuthProvider.');
  }
  return ctx;
}

