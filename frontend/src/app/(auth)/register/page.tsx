"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useTranslation } from "react-i18next";
import { clientApi, ApiError } from "@/lib/api-client";
import { validatePassword } from "@/lib/password-validation";
import { toast } from "sonner";

function PasswordChecklist({ password }: { password: string }) {
  const { t } = useTranslation();
  const v = validatePassword(password);

  const rules = [
    { key: "minLength", met: v.minLength, label: t("auth.register.passwordMinLength") },
    { key: "lowercase", met: v.hasLowercase, label: t("auth.register.passwordLowercase") },
    { key: "uppercase", met: v.hasUppercase, label: t("auth.register.passwordUppercase") },
    { key: "digit", met: v.hasDigit, label: t("auth.register.passwordDigit") },
    { key: "special", met: v.hasSpecial, label: t("auth.register.passwordSpecial") },
  ];

  if (!password) return null;

  return (
    <div className="space-y-1.5 mt-2">
      <p className="text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
        {t("auth.register.passwordRequirements")}
      </p>
      {rules.map((rule) => (
        <div key={rule.key} className="flex items-center gap-2">
          <span
            className={`material-symbols-outlined text-sm ${
              rule.met ? "text-on-tertiary-fixed-variant" : "text-on-surface-variant/50"
            }`}
          >
            {rule.met ? "check_circle" : "radio_button_unchecked"}
          </span>
          <span
            className={`text-xs ${
              rule.met ? "text-on-tertiary-fixed-variant font-medium" : "text-on-surface-variant"
            }`}
          >
            {rule.label}
          </span>
        </div>
      ))}
    </div>
  );
}

export default function RegisterPage() {
  const { t } = useTranslation();
  const router = useRouter();
  const [fullname, setFullname] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tenantName, setTenantName] = useState("");
  const [acceptPrivacyPolicy, setAcceptPrivacyPolicy] = useState(false);
  const [acceptTerms, setAcceptTerms] = useState(false);
  const [consentError, setConsentError] = useState(false);
  const [loading, setLoading] = useState(false);

  const passwordValidation = validatePassword(password);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!fullname || !email || !password || !tenantName) return;

    if (!acceptPrivacyPolicy || !acceptTerms) {
      setConsentError(true);
      return;
    }
    setConsentError(false);

    if (!passwordValidation.isValid) return;

    setLoading(true);
    try {
      await clientApi.post("/auth/", {
        tenant: { name: tenantName },
        user_fullname: fullname,
        user_email: email,
        user_password: password,
        accept_privacy_policy: acceptPrivacyPolicy,
        accept_terms: acceptTerms,
      });
      toast.custom(() => (
        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
          <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
          </div>
          <div className="flex flex-col">
            <p className="text-on-surface font-bold text-sm tracking-tight">{t("auth.register.accountCreated")}</p>
            <p className="text-on-surface-variant text-xs font-medium">{t("auth.register.accountCreatedMessage")}</p>
          </div>
        </div>
      ), { position: "bottom-left", duration: 4000 });
      router.push("/login");
    } catch (err) {
      let message = t("auth.register.emailTaken");

      if (err instanceof ApiError) {
        if (err.status === 429) {
          const seconds = err.retryAfter || 60;
          message = t("auth.register.rateLimited", { seconds });
        } else if (err.body && typeof err.body === "object" && "detail" in err.body) {
          const detail = (err.body as { detail: string }).detail;
          if (typeof detail === "string") message = detail;
        }
      }

      toast.custom(() => (
        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
          <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
          </div>
          <div className="flex flex-col">
            <p className="text-on-surface font-bold text-sm tracking-tight">{t("auth.register.registrationFailed")}</p>
            <p className="text-on-surface-variant text-xs font-medium">{message}</p>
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
          {t("auth.register.title")}
        </h1>
        <p className="text-on-surface-variant mt-1">
          {t("auth.register.subtitle")}
        </p>
      </div>
      <form onSubmit={handleSubmit} className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 space-y-6">
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            {t("auth.register.workspace")}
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
            {t("auth.register.fullName")}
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
            {t("auth.register.email")}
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
            {t("auth.register.password")}
          </label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={t("auth.register.passwordPlaceholder")}
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
            required
            minLength={8}
            maxLength={128}
          />
          <PasswordChecklist password={password} />
        </div>

        {/* Consent checkboxes */}
        <div className="space-y-3">
          <label className="flex items-start gap-3 bg-surface-container-low rounded-lg p-4 cursor-pointer">
            <input
              type="checkbox"
              checked={acceptPrivacyPolicy}
              onChange={(e) => { setAcceptPrivacyPolicy(e.target.checked); setConsentError(false); }}
              className="mt-0.5 w-4 h-4 accent-primary shrink-0"
            />
            <span className="text-sm text-on-surface">
              {t("auth.register.acceptPrivacyPolicy")}{" "}
              <Link href="/privacy" target="_blank" className="text-primary font-medium hover:underline">
                {t("auth.register.privacyPolicyLink")}
              </Link>
            </span>
          </label>
          <label className="flex items-start gap-3 bg-surface-container-low rounded-lg p-4 cursor-pointer">
            <input
              type="checkbox"
              checked={acceptTerms}
              onChange={(e) => { setAcceptTerms(e.target.checked); setConsentError(false); }}
              className="mt-0.5 w-4 h-4 accent-primary shrink-0"
            />
            <span className="text-sm text-on-surface">
              {t("auth.register.acceptTerms")}{" "}
              <Link href="/terms" target="_blank" className="text-primary font-medium hover:underline">
                {t("auth.register.termsLink")}
              </Link>
            </span>
          </label>
          {consentError && (
            <p className="text-xs font-medium text-error">
              {t("auth.register.consentRequired")}
            </p>
          )}
        </div>

        <button
          type="submit"
          disabled={loading || !passwordValidation.isValid}
          className="w-full bg-primary text-on-primary py-3 rounded font-bold text-sm hover:opacity-95 transition-all disabled:opacity-50"
        >
          {loading ? t("auth.register.submitting") : t("auth.register.submit")}
        </button>
      </form>
      <p className="text-sm text-on-surface-variant text-center">
        {t("auth.register.hasAccount")}{" "}
        <Link href="/login" className="text-primary font-semibold">
          {t("auth.register.signIn")}
        </Link>
      </p>
    </div>
  );
}
