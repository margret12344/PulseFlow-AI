import { useQueryClient } from '@tanstack/react-query';
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { tokenStore, ApiError } from '@/api/client';
import { api } from '@/api/endpoints';
import type { Role, User } from '@/api/types';
import { getRole } from '@/lib/utils';

export type Session = { user: User; role: Role; expiresAt: number };
type Auth = { session: Session | null; expired: boolean; signIn: (email: string, password: string) => Promise<void>; signOut: () => void };
const AuthContext = createContext<Auth | null>(null);
export const useAuth = () => {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error('Missing auth provider');
  return auth;
};

export function expirationTime(token: string): number {
  try {
    const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/'))) as { exp?: unknown };
    if (typeof payload.exp === 'number' && Number.isFinite(payload.exp)) return payload.exp * 1000;
  } catch { /* Reject malformed access tokens without including them in errors. */ }
  throw new ApiError('The server returned an invalid session. Sign in again.');
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [session, setSession] = useState<Session | null>(null);
  const [expired, setExpired] = useState(false);
  const pendingLogin = useRef<AbortController | null>(null);

  const end = useCallback((invalid: boolean) => {
    pendingLogin.current?.abort();
    tokenStore.clear();
    void queryClient.cancelQueries();
    queryClient.clear();
    setSession(null);
    setExpired(invalid);
  }, [queryClient]);

  useEffect(() => tokenStore.subscribe(() => end(true)), [end]);
  useEffect(() => {
    if (!session) return;
    const check = () => { if (Date.now() >= session.expiresAt) end(true); };
    const timer = window.setTimeout(check, Math.max(0, session.expiresAt - Date.now()));
    window.addEventListener('focus', check);
    return () => { window.clearTimeout(timer); window.removeEventListener('focus', check); };
  }, [end, session]);

  const signIn = useCallback(async (email: string, password: string) => {
    pendingLogin.current?.abort();
    const controller = new AbortController();
    pendingLogin.current = controller;
    try {
      const { access_token, token_type } = await api.login(email, password, controller.signal);
      if (token_type !== 'bearer') throw new ApiError('The server returned an unsupported session.');
      const expiresAt = expirationTime(access_token);
      const { user, roles } = await api.identity(access_token, controller.signal);
      const role = getRole(roles);
      if (!user.is_active || !role) throw new ApiError('Your account does not have access to this workspace.', 403);
      if (expiresAt <= Date.now()) throw new ApiError('The server returned an expired session. Sign in again.', 401);
      if (controller.signal.aborted) return;
      queryClient.clear();
      tokenStore.set(access_token);
      setExpired(false);
      setSession({ user, role, expiresAt });
    } finally {
      if (pendingLogin.current === controller) pendingLogin.current = null;
    }
  }, [queryClient]);

  return <AuthContext.Provider value={{ session, expired, signIn, signOut: () => end(false) }}>{children}</AuthContext.Provider>;
}
