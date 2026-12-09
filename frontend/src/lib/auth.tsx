import { createContext, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api } from "./api";
import type { AccountPayload, NextStep, User } from "./types";

interface AuthState {
  user: User | null;
  loading: boolean;
  emailVerified: boolean;
  nextStep: NextStep;
  refresh: () => Promise<void>;
  signIn: (email: string, password: string) => Promise<AccountPayload>;
  signUp: (payload: Record<string, unknown>) => Promise<AccountPayload>;
  signOut: () => Promise<void>;
  setNextStep: (step: NextStep) => void;
}

const AuthContext = createContext<AuthState | null>(null);

interface MeResponse extends AccountPayload {
  email_verified: boolean;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [emailVerified, setEmailVerified] = useState(false);
  const [nextStep, setNextStep] = useState<NextStep>("onboarding");

  async function refresh() {
    try {
      const data = await api.get<MeResponse>("/api/auth/me/");
      setUser(data.user);
      setEmailVerified(data.email_verified);
      setNextStep(data.next_step);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function signIn(email: string, password: string) {
    const data = await api.post<AccountPayload>("/api/auth/login/", { email, password });
    setUser(data.user);
    setNextStep(data.next_step);
    setEmailVerified(data.user.email_verified);
    return data;
  }

  async function signUp(payload: Record<string, unknown>) {
    const data = await api.post<AccountPayload>("/api/auth/signup/", payload);
    setUser(data.user);
    setNextStep(data.next_step);
    setEmailVerified(data.user.email_verified);
    return data;
  }

  async function signOut() {
    await api.post("/api/auth/logout/");
    setUser(null);
    setNextStep("onboarding");
  }

  const value = useMemo(
    () => ({ user, loading, emailVerified, nextStep, refresh, signIn, signUp, signOut, setNextStep }),
    [user, loading, emailVerified, nextStep],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
