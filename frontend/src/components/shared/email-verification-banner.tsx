"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useAuth } from "@/providers/auth-provider";
import apiClient from "@/lib/api-client";
import { toast } from "sonner";

const ENABLE_EMAIL_VERIFICATION =
  process.env.NEXT_PUBLIC_ENABLE_EMAIL_VERIFICATION === "true";

export function EmailVerificationBanner() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [sending, setSending] = useState(false);

  if (!ENABLE_EMAIL_VERIFICATION || !user || user.email_verified_at) return null;

  async function handleResend() {
    setSending(true);
    try {
      await apiClient.post("/auth/verify-email/resend");
      toast.success(t("emailVerification.sent"));
    } catch {
      toast.error(t("emailVerification.failed"));
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="bg-surface-container-high/60 px-8 py-3 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <span className="material-symbols-outlined text-lg text-on-surface-variant">
          mark_email_unread
        </span>
        <p className="text-sm text-on-surface-variant">
          {t("emailVerification.message")}{" "}
          <span className="text-on-surface-variant/60">
            {t("emailVerification.sentTo")}{" "}
            <span className="font-medium text-on-surface">{user.email}</span>
          </span>
        </p>
      </div>
      <button
        onClick={handleResend}
        disabled={sending}
        className="text-xs font-bold text-primary-container hover:opacity-80 transition-opacity disabled:opacity-50 shrink-0"
      >
        {sending ? t("emailVerification.sending") : t("emailVerification.resend")}
      </button>
    </div>
  );
}
