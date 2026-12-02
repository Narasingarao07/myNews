import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, clearStoredTokens, getStoredTokens, setStoredTokens } from "@/lib/api";
import type { AuthResponse, User } from "@/types/news";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (name: string, email: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  toggleTheme: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function applyThemeClass(theme: "light" | "dark") {
  const root = document.documentElement;
  if (theme === "dark") {
    root.classList.add("dark");
  } else {
    root.classList.remove("dark");
  }
  localStorage.setItem("mynews_theme", theme);
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const savedTheme = (localStorage.getItem("mynews_theme") as "light" | "dark") || "light";
    applyThemeClass(savedTheme);
  }, []);

  const refreshUser = useCallback(async () => {
    const { accessToken } = getStoredTokens();
    if (!accessToken) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<User>("/auth/me");
      setUser(data);
      applyThemeClass(data.theme_preference);
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string) => {
    const { data } = await api.post<AuthResponse>("/auth/login", { email, password });
    if (!data?.access_token || !data?.user) {
      throw new Error("Invalid API response. Verify VITE_API_URL in Vercel points to your Render backend.");
    }
    setStoredTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    applyThemeClass(data.user.theme_preference);
    return data.user;
  };

  const register = async (name: string, email: string, password: string) => {
    const { data } = await api.post<AuthResponse>("/auth/register", { name, email, password });
    if (!data?.access_token || !data?.user) {
      throw new Error("Invalid API response. Verify VITE_API_URL in Vercel points to your Render backend.");
    }
    setStoredTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    applyThemeClass(data.user.theme_preference);
    return data.user;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // ignore network error on logout
    }
    clearStoredTokens();
    setUser(null);
  };

  const toggleTheme = async () => {
    const current = document.documentElement.classList.contains("dark") ? "dark" : "light";
    const next = current === "dark" ? "light" : "dark";
    applyThemeClass(next);
    if (user) {
      setUser({ ...user, theme_preference: next });
      try {
        await api.put("/users/theme", { theme_preference: next });
      } catch {
        // keep optimistic local theme
      }
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser, toggleTheme }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
