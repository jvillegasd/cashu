"use client";

import { useActionState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { login, type LoginState } from "@/lib/actions/auth";
import { ENABLE_REGISTRATION } from "@/lib/use-mock-or-api";

export default function LoginPage() {
  const { t } = useTranslation();
  const [state, action, pending] = useActionState<LoginState | undefined, FormData>(login, undefined);

  return (
    <div className="space-y-8">
      <div>
        <Link
          href="/"
          className="inline-flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface transition-colors mb-6"
        >
          <span className="material-symbols-outlined text-lg">arrow_back</span>
          {t("auth.backToHome")}
        </Link>
        <h1 className="text-3xl font-extrabold tracking-tighter text-on-surface">
          {t("auth.login.title")}
        </h1>
        <p className="text-on-surface-variant mt-1">
          {t("auth.login.subtitle")}
        </p>
      </div>
      <form action={action} className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 space-y-6">
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            {t("auth.login.email")}
          </label>
          <input
            type="email"
            name="email"
            placeholder={t("auth.login.emailPlaceholder")}
            className="w-full bg-surface-container-low rounded-lg py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
            required
          />
        </div>
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            {t("auth.login.password")}
          </label>
          <input
            type="password"
            name="password"
            placeholder={t("auth.login.passwordPlaceholder")}
            className="w-full bg-surface-container-low rounded-lg py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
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
          className="w-full bg-primary text-on-primary py-3 rounded-lg font-bold text-sm hover:opacity-95 transition-all disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {pending ? <><Loader2 className="size-4 animate-spin" /> {t("auth.login.submitting")}</> : t("auth.login.submit")}
        </button>
      </form>
      {ENABLE_REGISTRATION && (
        <p className="text-sm text-on-surface-variant text-center">
          {t("auth.login.noAccount")}{" "}
          <Link href="/register" className="text-primary font-semibold">
            {t("auth.login.createAccount")}
          </Link>
        </p>
      )}
    </div>
  );
}
