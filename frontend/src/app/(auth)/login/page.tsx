"use client";

import { useState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { useAuth } from "@/providers/auth-provider";
import { ENABLE_REGISTRATION } from "@/lib/use-mock-or-api";
import { toast } from "sonner";

export default function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!email || !password) return;
    setLoading(true);
    try {
      await login(email, password);
    } catch {
      toast.custom(() => (
        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
          <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
          </div>
          <div className="flex flex-col">
            <p className="text-on-surface font-bold text-sm tracking-tight">Login Failed</p>
            <p className="text-on-surface-variant text-xs font-medium">Invalid email or password</p>
          </div>
        </div>
      ), { position: "bottom-left", duration: 4000 });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tighter text-on-surface">
          Welcome back
        </h1>
        <p className="text-on-surface-variant mt-1">
          Sign in to your Cashu account
        </p>
      </div>
      <form onSubmit={handleSubmit} className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 space-y-6">
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            Email
          </label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
            required
          />
        </div>
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            Password
          </label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
            required
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="w-full bg-primary text-on-primary py-3 rounded font-bold text-sm hover:opacity-95 transition-all disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {loading ? <><Loader2 className="size-4 animate-spin" /> Signing in...</> : "Sign In"}
        </button>
      </form>
      {ENABLE_REGISTRATION && (
        <p className="text-sm text-on-surface-variant text-center">
          Don&apos;t have an account?{" "}
          <Link href="/register" className="text-primary font-semibold">
            Create one
          </Link>
        </p>
      )}
    </div>
  );
}
