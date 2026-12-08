import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, setUnauthorizedHandler, tokenStore, type Me, type Role } from "./api";

interface AuthState {
  me: Me | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<Me>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  const clear = useCallback(() => {
    tokenStore.clear();
    setMe(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(clear);
    if (!tokenStore.get()) {
      setLoading(false);
      return;
    }
    api<Me>("GET", "/auth/me")
      .then(setMe)
      .catch(clear)
      .finally(() => setLoading(false));
  }, [clear]);

  const login = async (email: string, password: string) => {
    const r = await api<{ token: string }>("POST", "/auth/login", { email, password });
    tokenStore.set(r.token);
    const user = await api<Me>("GET", "/auth/me");
    setMe(user);
    return user;
  };

  const logout = async () => {
    try {
      await api("POST", "/auth/logout");
    } finally {
      clear();
    }
  };

  return <AuthContext.Provider value={{ me, loading, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

export function homeFor(role: Role): string {
  return role === "ADMIN" ? "/admin" : role === "COUNSELOR" ? "/counselor" : "/dashboard";
}
