"use client";

import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import apiClient from "@/lib/api-client";
import { getToken, setToken, clearToken } from "@/lib/auth";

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

  // Try to restore session on mount
  useEffect(() => {
    async function init() {
      // If access token exists in sessionStorage, use it directly
      if (getToken()) {
        await refreshUser();
        setIsLoading(false);
        return;
      }

      // No token — only attempt refresh if we're on a protected page
      // (middleware ensures cookie exists for protected pages)
      const isPublicPage = ["/login", "/register"].some((p) =>
        window.location.pathname.startsWith(p)
      );
      if (isPublicPage) {
        setIsLoading(false);
        return;
      }

      try {
        // On a protected page with no token — refresh via cookie
        const { data } = await apiClient.put("/auth/tokens");
        setToken(data.access_token);
        await refreshUser();
      } catch {
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    }
    init();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const { data } = await apiClient.post("/auth/tokens", { email, password });
    setToken(data.access_token);
    await refreshUser();
    router.push("/");
  }, [refreshUser, router]);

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
