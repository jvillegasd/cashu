"use client";

import { useActionState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { login, type LoginState } from "@/lib/actions/auth";
import { ENABLE_REGISTRATION } from "@/lib/use-mock-or-api";

export default function LoginPage() {
  const [state, action, pending] = useActionState<LoginState | undefined, FormData>(login, undefined);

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
      <form action={action} className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 space-y-6">
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            Email
          </label>
          <input
            type="email"
            name="email"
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
            name="password"
            placeholder="Enter your password"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
            required
          />
        </div>
        {state?.error && (
          <div className="flex items-center gap-3 bg-error-container/10 border border-error/20 rounded-lg p-3">
            <span className="material-symbols-outlined text-error text-lg">error</span>
            <p className="text-error text-sm font-medium">{state.error}</p>
          </div>
        )}
        <button
          type="submit"
          disabled={pending}
          className="w-full bg-primary text-on-primary py-3 rounded font-bold text-sm hover:opacity-95 transition-all disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {pending ? <><Loader2 className="size-4 animate-spin" /> Signing in...</> : "Sign In"}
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
