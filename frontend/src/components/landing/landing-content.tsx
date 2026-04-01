"use client";

import Link from "next/link";
import { useTranslation } from "react-i18next";
import { cn } from "@/lib/utils";
import { ThemeToggleCompact } from "@/components/shared/theme-toggle";
import { LanguageSwitcher } from "@/components/landing/language-switcher";

const features = [
  {
    icon: "account_balance_wallet",
    titleKey: "landing.features.budgets.title",
    descKey: "landing.features.budgets.description",
  },
  {
    icon: "receipt_long",
    titleKey: "landing.features.transactions.title",
    descKey: "landing.features.transactions.description",
  },
  {
    icon: "autorenew",
    titleKey: "landing.features.recurrent.title",
    descKey: "landing.features.recurrent.description",
  },
  {
    icon: "bar_chart",
    titleKey: "landing.features.insights.title",
    descKey: "landing.features.insights.description",
  },
] as const;

export function LandingContent() {
  const { t } = useTranslation();

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Nav */}
      <nav className="glass-nav shadow-ambient sticky top-0 z-50 flex items-center justify-between px-6 md:px-12 h-16">
        <span className="text-xl font-bold tracking-tighter text-on-surface">
          Cashu
        </span>
        <div className="flex items-center gap-3">
          <LanguageSwitcher />
          <ThemeToggleCompact />
          <Link
            href="/login"
            className="text-sm font-medium text-on-surface-variant hover:text-on-surface transition-colors px-3 py-2"
          >
            {t("landing.nav.login")}
          </Link>
          <Link
            href="/register"
            className="bg-primary text-primary-foreground text-sm font-semibold px-5 py-2.5 rounded-lg hover:opacity-95 active:scale-[0.98] transition-all shadow-ambient"
          >
            {t("landing.nav.getStarted")}
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="flex-1 flex flex-col items-center justify-center text-center px-6 py-20 md:py-32">
        <div className="max-w-3xl mx-auto space-y-8">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-surface-container-low text-on-surface-variant text-xs font-semibold tracking-wide">
            <span className="material-symbols-outlined text-sm text-on-tertiary-fixed-variant">
              verified
            </span>
            {t("landing.hero.badge")}
          </div>

          <h1 className="text-5xl md:text-7xl font-extrabold tracking-tighter text-on-surface leading-[0.95]">
            {t("landing.hero.title")}
          </h1>

          <p className="text-lg md:text-xl text-on-surface-variant max-w-xl mx-auto leading-relaxed">
            {t("landing.hero.subtitle")}
          </p>

          <div className="flex items-center justify-center gap-4 pt-4">
            <Link
              href="/register"
              className="bg-primary text-primary-foreground font-bold text-sm px-8 py-4 rounded-lg hover:opacity-95 active:scale-[0.98] transition-all shadow-xl shadow-primary/20"
            >
              {t("landing.hero.cta")}
            </Link>
            <Link
              href="/login"
              className="text-sm font-semibold text-on-surface-variant hover:text-on-surface transition-colors px-6 py-4"
            >
              {t("landing.hero.login")}
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="px-6 md:px-12 pb-20 md:pb-32">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16">
            <p className="text-[10px] font-bold uppercase tracking-[0.25em] text-on-surface-variant mb-4">
              {t("landing.features.label")}
            </p>
            <h2 className="text-3xl md:text-4xl font-extrabold tracking-tighter text-on-surface">
              {t("landing.features.title")}
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {features.map((feature) => (
              <div
                key={feature.titleKey}
                className="bg-surface-container-lowest rounded-xl shadow-ambient p-8 group hover:bg-surface-container-high/30 transition-all"
              >
                <div className={cn(
                  "w-12 h-12 rounded-xl flex items-center justify-center mb-5",
                  "bg-primary text-primary-foreground"
                )}>
                  <span className="material-symbols-outlined text-xl">
                    {feature.icon}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-on-surface mb-2">
                  {t(feature.titleKey)}
                </h3>
                <p className="text-sm text-on-surface-variant leading-relaxed">
                  {t(feature.descKey)}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-6 md:px-12 pb-20 md:pb-32">
        <div className="max-w-3xl mx-auto text-center bg-primary rounded-2xl p-12 md:p-16 shadow-xl shadow-primary/10 relative overflow-hidden">
          <div className="relative z-10">
            <h2 className="text-2xl md:text-3xl font-extrabold tracking-tighter text-primary-foreground mb-4">
              {t("landing.cta.title")}
            </h2>
            <p className="text-sm text-primary-foreground/70 mb-8 max-w-md mx-auto">
              {t("landing.cta.subtitle")}
            </p>
            <Link
              href="/register"
              className="inline-flex items-center gap-2 bg-primary-foreground text-primary font-bold text-sm px-8 py-4 rounded-lg hover:opacity-95 active:scale-[0.98] transition-all"
            >
              {t("landing.cta.button")}
              <span className="material-symbols-outlined text-lg">
                arrow_forward
              </span>
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-outline-variant/15 px-6 md:px-12 py-8">
        <div className="max-w-5xl mx-auto flex items-center justify-between">
          <span className="text-sm text-on-surface-variant">
            {t("landing.footer.copy", { year: new Date().getFullYear() })}
          </span>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <ThemeToggleCompact />
          </div>
        </div>
      </footer>
    </div>
  );
}
