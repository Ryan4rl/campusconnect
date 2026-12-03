"use client";

/** Browser auth state: token pair in localStorage, current user in context. */

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import * as authApi from "@/services/auth";
import type { TokenPair, UserMe } from "@/types/auth";

const KEY = "cc_tokens";

interface AuthState {
  user: UserMe | null;
  accessToken: string | null;
  ready: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (fullName: string, email: string, password: string) => Promise<void>;
  signOut: () => void;
}

const Ctx = createContext<AuthState | null>(null);

function loadTokens(): TokenPair | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as TokenPair) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserMe | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const tokens = loadTokens();
    if (!tokens) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- no session to restore
      setReady(true);
      return;
    }
    authApi
      .getCurrentUser(tokens.access_token)
      .then((me) => {
        setUser(me);
        setAccessToken(tokens.access_token);
      })
      .catch(() => {
        try { localStorage.removeItem(KEY); } catch { /* storage unavailable */ }
      })
      .finally(() => setReady(true));
  }, []);

  const persist = useCallback((tokens: TokenPair) => {
    try {
      localStorage.setItem(KEY, JSON.stringify(tokens));
    } catch {
      throw new Error("Could not save your session in this browser.");
    }
    setAccessToken(tokens.access_token);
  }, []);

  const signIn = useCallback(async (email: string, password: string) => {
    const tokens = await authApi.login({ email, password });
    persist(tokens);
    setUser(await authApi.getCurrentUser(tokens.access_token));
  }, [persist]);

  const signUp = useCallback(async (fullName: string, email: string, password: string) => {
    await authApi.register({ full_name: fullName, email, password });
    await signIn(email, password);
  }, [signIn]);

  const signOut = useCallback(() => {
    try { localStorage.removeItem(KEY); } catch { /* storage unavailable */ }
    setUser(null);
    setAccessToken(null);
  }, []);

  const value = useMemo(
    () => ({ user, accessToken, ready, signIn, signUp, signOut }),
    [user, accessToken, ready, signIn, signUp, signOut],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
