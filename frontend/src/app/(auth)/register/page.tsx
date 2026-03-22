"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import apiClient from "@/lib/api-client";
import { toast } from "sonner";

export default function RegisterPage() {
  const router = useRouter();
  const [fullname, setFullname] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tenantName, setTenantName] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!fullname || !email || !password || !tenantName) return;
    setLoading(true);
    try {
      await apiClient.post("/auth/", {
        tenant: { name: tenantName },
        user_fullname: fullname,
        user_email: email,
        user_password: password,
      });
      toast.custom(() => (
        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
          <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
          </div>
          <div className="flex flex-col">
            <p className="text-on-surface font-bold text-sm tracking-tight">Account Created</p>
            <p className="text-on-surface-variant text-xs font-medium">You can now sign in</p>
          </div>
        </div>
      ), { position: "bottom-left", duration: 4000 });
      router.push("/login");
    } catch {
      toast.custom(() => (
        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
          <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
          </div>
          <div className="flex flex-col">
            <p className="text-on-surface font-bold text-sm tracking-tight">Registration Failed</p>
            <p className="text-on-surface-variant text-xs font-medium">Email or workspace name may already be taken</p>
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
          Create account
        </h1>
        <p className="text-on-surface-variant mt-1">
          Start tracking your finances with Cashu
        </p>
      </div>
      <form onSubmit={handleSubmit} className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 space-y-6">
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            Workspace Name
          </label>
          <input
            type="text"
            value={tenantName}
            onChange={(e) => setTenantName(e.target.value)}
            placeholder="My Budget"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
            required
          />
        </div>
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            Full Name
          </label>
          <input
            type="text"
            value={fullname}
            onChange={(e) => setFullname(e.target.value)}
            placeholder="John Doe"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
            required
          />
        </div>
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
            placeholder="Min 8 characters"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
            required
            minLength={8}
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="w-full bg-primary text-on-primary py-3 rounded font-bold text-sm hover:opacity-95 transition-all disabled:opacity-50"
        >
          {loading ? "Creating..." : "Create Account"}
        </button>
      </form>
      <p className="text-sm text-on-surface-variant text-center">
        Already have an account?{" "}
        <Link href="/login" className="text-primary font-semibold">
          Sign in
        </Link>
      </p>
    </div>
  );
}
