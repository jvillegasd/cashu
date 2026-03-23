"use client";

import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import apiClient from "@/lib/api-client";
import { setToken, clearToken } from "@/lib/auth";

interface User {
  id: number;
  fullname: string;
  email: string;
  role: { id: number; name: string; detailed_name: string };
  tenant_id: number | null;
  email_verified_at: string | null;
}

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();

  const refreshUser = useCallback(async () => {
    try {
      const { data } = await apiClient.get("/auth/me");
      setUser(data);
    } catch {
      setUser(null);
      clearToken();
    }
  }, []);

  // Restore session on mount — interceptor handles 401 refresh automatically
  useEffect(() => {
    async function init() {
      const isPublicPage = ["/login", "/register"].some((p) =>
        window.location.pathname.startsWith(p)
      );
      if (isPublicPage) {
        setIsLoading(false);
        return;
      }

      // GET /auth/me — if token is valid, succeeds directly.
      // If expired/missing, interceptor refreshes via cookie and retries.
      // If refresh also fails, interceptor redirects to /login.
      await refreshUser();
      setIsLoading(false);
    }
    init();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const { data } = await apiClient.post("/auth/tokens", { email, password });
    setToken(data.access_token);
    await refreshUser();
    window.location.href = "/";
  }, [refreshUser]);

  const logout = useCallback(async () => {
    try {
      await apiClient.delete("/auth/tokens");
    } catch {
      // Ignore — token may already be expired
    }
    clearToken();
    setUser(null);
    router.push("/login");
  }, [router]);

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: !!user,
        login,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
