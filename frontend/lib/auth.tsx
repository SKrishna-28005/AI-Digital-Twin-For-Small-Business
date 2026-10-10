"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { api } from "@/lib/api";
import { disableGoogleAutoSelect } from "@/lib/google";
import { clearToken, getToken, setToken } from "@/lib/session";
import type { Subscription, User } from "@/lib/types";

interface AuthContextValue {
  user: User | null;
  subscription: Subscription | null;
  loading: boolean;
  isActive: boolean;
  loginWithGoogle: (credential: string) => Promise<void>;
  loginWithGoogleToken: (accessToken: string) => Promise<void>;
  registerWithPassword: (email: string, password: string, name?: string) => Promise<void>;
  loginWithPassword: (email: string, password: string) => Promise<void>;
  devLogin: (email?: string) => Promise<void>;
  logout: () => void;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function statusIsActive(sub: Subscription | null): boolean {
  return sub?.status === "trialing" || sub?.status === "active";
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [subscription, setSubscription] = useState<Subscription | null>(null);
  const [loading, setLoading] = useState(true);

  const applySession = useCallback(
    (u: User, sub: Subscription | null) => {
      setUser(u);
      setSubscription(sub);
    },
    [],
  );

  const refresh = useCallback(async () => {
    if (!getToken()) {
      setUser(null);
      setSubscription(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.me();
      applySession(res.user, res.subscription);
    } catch {
      clearToken();
      setUser(null);
      setSubscription(null);
    } finally {
      setLoading(false);
    }
  }, [applySession]);

  useEffect(() => {
    // Initial session hydration on mount.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void refresh();
  }, [refresh]);

  const loginWithGoogle = useCallback(
    async (credential: string) => {
      const res = await api.googleLogin(credential);
      setToken(res.access_token);
      applySession(res.user, res.subscription);
    },
    [applySession],
  );

  const loginWithGoogleToken = useCallback(
    async (accessToken: string) => {
      const res = await api.googleAccessLogin(accessToken);
      setToken(res.access_token);
      applySession(res.user, res.subscription);
    },
    [applySession],
  );

  const registerWithPassword = useCallback(
    async (email: string, password: string, name?: string) => {
      const res = await api.register(email, password, name);
      setToken(res.access_token);
      applySession(res.user, res.subscription);
    },
    [applySession],
  );

  const loginWithPassword = useCallback(
    async (email: string, password: string) => {
      const res = await api.passwordLogin(email, password);
      setToken(res.access_token);
      applySession(res.user, res.subscription);
    },
    [applySession],
  );

  const devLogin = useCallback(
    async (email?: string) => {
      const res = await api.devLogin(email);
      setToken(res.access_token);
      applySession(res.user, res.subscription);
    },
    [applySession],
  );

  const logout = useCallback(() => {
    // Stop GSI from auto-signing this browser session straight back in.
    disableGoogleAutoSelect();
    clearToken();
    setUser(null);
    setSubscription(null);
  }, []);

  const value: AuthContextValue = {
    user,
    subscription,
    loading,
    isActive: statusIsActive(subscription),
    loginWithGoogle,
    loginWithGoogleToken,
    registerWithPassword,
    loginWithPassword,
    devLogin,
    logout,
    refresh,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
