"use client";

import { createContext, useContext } from "react";
import { logout as logoutAction } from "@/lib/actions/auth";

interface User {
  id: number;
  fullname: string;
  email: string;
  role: { id: number; name: string; detailed_name: string };
  permissions: string[];
  tenant_id: number | null;
  email_verified_at: string | null;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

export function AuthProvider({
  children,
  initialUser,
}: {
  children: React.ReactNode;
  initialUser: User | null;
}) {
  return (
    <AuthContext.Provider
      value={{
        user: initialUser,
        isAuthenticated: !!initialUser,
        logout: () => logoutAction(),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
