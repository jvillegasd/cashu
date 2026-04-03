"use client";

import Link from "next/link";
import { useTranslation } from "react-i18next";
import { ThemeToggleCompact } from "@/components/shared/theme-toggle";
import { LanguageSwitcher } from "@/components/landing/language-switcher";
import { CashuLogo } from "@/components/shared/cashu-logo";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { t } = useTranslation();

  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      {/* Mobile header */}
      <div className="md:hidden bg-gradient-to-br from-primary-container to-[#0b1c30] dark:to-[#0a1220] px-6 py-5 flex items-center justify-between">
        <Link
          href="/"
          className="flex items-center gap-2 text-xl font-bold tracking-tighter text-on-primary-container"
        >
          <CashuLogo size={28} />
          Cashu
        </Link>
        <div className="flex items-center gap-2">
          <LanguageSwitcher />
          <ThemeToggleCompact />
        </div>
      </div>

      {/* Desktop branding panel */}
      <div className="hidden md:flex md:w-5/12 bg-gradient-to-br from-primary-container to-[#0b1c30] dark:to-[#0a1220] p-12 flex-col justify-between relative overflow-hidden">
        <Link
          href="/"
          className="flex items-center gap-2 text-xl font-bold tracking-tighter text-on-primary-container"
        >
          <CashuLogo size={28} />
          Cashu
        </Link>

        <div className="space-y-8">
          <h2 className="text-2xl md:text-3xl font-extrabold tracking-tighter text-on-primary-container leading-tight">
            {t("auth.tagline")}
          </h2>
          <div className="space-y-4">
            {(["feature1", "feature2", "feature3"] as const).map((key) => (
              <div
                key={key}
                className="flex items-center gap-3 text-on-primary-container/70"
              >
                <span className="material-symbols-outlined text-lg text-tertiary-fixed">
                  check_circle
                </span>
                <span className="text-sm font-medium">
                  {t(`auth.${key}`)}
                </span>
              </div>
            ))}
          </div>
        </div>

        <p className="text-xs text-on-primary-container/40">
          {t("landing.footer.copy", { year: new Date().getFullYear() })}
        </p>

        {/* Decorative background icon */}
        <span className="material-symbols-outlined absolute -bottom-8 -right-8 text-[200px] text-on-primary-container/[0.03] select-none pointer-events-none">
          insights
        </span>
      </div>

      {/* Form panel */}
      <div className="flex-1 flex flex-col bg-surface min-h-0 md:min-h-screen">
        {/* Desktop controls */}
        <div className="hidden md:flex items-center justify-end gap-2 px-8 pt-6">
          <LanguageSwitcher />
          <ThemeToggleCompact />
        </div>

        <div className="flex-1 flex items-center justify-center p-8">
          <div className="w-full max-w-md">{children}</div>
        </div>
      </div>
    </div>
  );
}
