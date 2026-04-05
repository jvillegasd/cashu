"use client";

import { useState } from "react";
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { cn } from "@/lib/utils";
import { ThemeToggleCompact } from "@/components/shared/theme-toggle";
import { LanguageSwitcher } from "@/components/landing/language-switcher";
import { HeroPreview } from "@/components/landing/hero-preview";
import { CashuLogo } from "@/components/shared/cashu-logo";

/* ─── Feature deep-dives config ─── */
const features = [
  {
    icon: "account_balance_wallet",
    titleKey: "landing.features.budgets.title",
    detailKey: "landing.features.budgets.detail",
  },
  {
    icon: "receipt_long",
    titleKey: "landing.features.transactions.title",
    detailKey: "landing.features.transactions.detail",
  },
  {
    icon: "autorenew",
    titleKey: "landing.features.recurrent.title",
    detailKey: "landing.features.recurrent.detail",
  },
  {
    icon: "bar_chart",
    titleKey: "landing.features.insights.title",
    detailKey: "landing.features.insights.detail",
  },
] as const;

/* ─── Trust badges ─── */
const trustBadges = [
  { icon: "account_balance_wallet", key: "landing.trust.unlimitedBudgets" },
  { icon: "currency_exchange", key: "landing.trust.multiCurrency" },
  { icon: "sync_alt", key: "landing.trust.importExport" },
  { icon: "lock", key: "landing.trust.private" },
] as const;

/* ─── How it works steps ─── */
const steps = [
  { icon: "person_add", num: "01", titleKey: "landing.howItWorks.step1.title", descKey: "landing.howItWorks.step1.description" },
  { icon: "edit_note", num: "02", titleKey: "landing.howItWorks.step2.title", descKey: "landing.howItWorks.step2.description" },
  { icon: "trending_up", num: "03", titleKey: "landing.howItWorks.step3.title", descKey: "landing.howItWorks.step3.description" },
] as const;

/* ─── Capabilities grid ─── */
const capabilities = [
  { icon: "calendar_month", titleKey: "landing.capabilities.calendar.title", descKey: "landing.capabilities.calendar.description" },
  { icon: "download", titleKey: "landing.capabilities.import.title", descKey: "landing.capabilities.import.description" },
  { icon: "currency_exchange", titleKey: "landing.capabilities.multiCurrency.title", descKey: "landing.capabilities.multiCurrency.description" },
  { icon: "notifications", titleKey: "landing.capabilities.alerts.title", descKey: "landing.capabilities.alerts.description" },
  { icon: "category", titleKey: "landing.capabilities.categories.title", descKey: "landing.capabilities.categories.description" },
  { icon: "shield", titleKey: "landing.capabilities.security.title", descKey: "landing.capabilities.security.description" },
] as const;

/* ─── Feature preview mini-cards ─── */
function BudgetPreview() {
  const rows = [
    { name: "Housing", spent: 1200, total: 1500, pct: 80 },
    { name: "Food", spent: 380, total: 400, pct: 95 },
    { name: "Transport", spent: 120, total: 150, pct: 80 },
    { name: "Entertainment", spent: 45, total: 100, pct: 45 },
  ];
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-6">
      <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-4">
        Monthly Budget
      </div>
      <div className="space-y-3">
        {rows.map((r) => (
          <div key={r.name} className="space-y-1.5">
            <div className="flex justify-between">
              <span className="text-xs font-medium text-on-surface">{r.name}</span>
              <span className="text-xs text-on-surface-variant">${r.spent} / ${r.total}</span>
            </div>
            <div className="h-1.5 bg-surface-container-low rounded-full overflow-hidden">
              <div className="h-full bg-primary rounded-full" style={{ width: `${r.pct}%` }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function TransactionPreview() {
  const txs = [
    { payee: "Grocery Store", cat: "Food", amount: -82.50, date: "Apr 1" },
    { payee: "Monthly Salary", cat: "Income", amount: 3200, date: "Apr 1" },
    { payee: "Netflix", cat: "Subscriptions", amount: -15.99, date: "Mar 30" },
    { payee: "Gas Station", cat: "Transport", amount: -45.00, date: "Mar 29" },
  ];
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-6">
      <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-4">
        Recent Transactions
      </div>
      <div className="space-y-3">
        {txs.map((tx) => (
          <div key={tx.payee} className="flex items-center justify-between">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-8 h-8 rounded-lg bg-surface-container-low flex items-center justify-center shrink-0">
                <span className="material-symbols-outlined text-on-surface-variant text-sm">
                  {tx.amount > 0 ? "arrow_downward" : "arrow_upward"}
                </span>
              </div>
              <div className="min-w-0">
                <p className="text-xs font-medium text-on-surface truncate">{tx.payee}</p>
                <p className="text-[10px] text-on-surface-variant">{tx.date}</p>
              </div>
            </div>
            <span className={cn("text-xs font-semibold", tx.amount > 0 ? "text-on-tertiary-fixed-variant" : "text-on-surface")}>
              {tx.amount > 0 ? "+" : ""}${Math.abs(tx.amount).toFixed(2)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

function RecurrentPreview() {
  const items = [
    { name: "Netflix", next: "Apr 15", amount: 15.99, icon: "play_circle" },
    { name: "Electricity", next: "Apr 20", amount: 145.00, icon: "bolt" },
    { name: "Gym Membership", next: "Apr 25", amount: 49.99, icon: "fitness_center" },
    { name: "Cloud Storage", next: "May 1", amount: 9.99, icon: "cloud" },
  ];
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-6">
      <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-4">
        Upcoming Payments
      </div>
      <div className="space-y-3">
        {items.map((item) => (
          <div key={item.name} className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-surface-container-low flex items-center justify-center">
                <span className="material-symbols-outlined text-on-surface-variant text-sm">{item.icon}</span>
              </div>
              <div>
                <p className="text-xs font-medium text-on-surface">{item.name}</p>
                <p className="text-[10px] text-on-surface-variant">{item.next}</p>
              </div>
            </div>
            <span className="text-xs font-semibold text-on-surface">${item.amount.toFixed(2)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function InsightsPreview() {
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-6">
      <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-4">
        Period Summary
      </div>
      <div className="grid grid-cols-3 gap-4 mb-5">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-1">Income</p>
          <p className="text-lg font-extrabold tracking-tighter text-on-tertiary-fixed-variant">$4,850</p>
        </div>
        <div>
          <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-1">Expenses</p>
          <p className="text-lg font-extrabold tracking-tighter text-on-surface">$2,340</p>
        </div>
        <div>
          <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-1">Saved</p>
          <p className="text-lg font-extrabold tracking-tighter text-on-tertiary-fixed-variant">$2,510</p>
        </div>
      </div>
      <div className="space-y-2">
        {[
          { label: "Housing", pct: 40, color: "bg-primary" },
          { label: "Food", pct: 25, color: "bg-tertiary-fixed" },
          { label: "Transport", pct: 15, color: "bg-secondary-container" },
          { label: "Other", pct: 20, color: "bg-surface-container-high" },
        ].map((bar) => (
          <div key={bar.label} className="flex items-center gap-3">
            <span className="text-[10px] text-on-surface-variant w-16">{bar.label}</span>
            <div className="flex-1 h-2 bg-surface-container-low rounded-full overflow-hidden">
              <div className={cn("h-full rounded-full", bar.color)} style={{ width: `${bar.pct}%` }} />
            </div>
            <span className="text-[10px] text-on-surface-variant w-8 text-right">{bar.pct}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}

const featurePreviews = [BudgetPreview, TransactionPreview, RecurrentPreview, InsightsPreview];

/* ═══════════════════════════════════════════
   Main Landing Content
   ═══════════════════════════════════════════ */

export function LandingContent() {
  const { t } = useTranslation();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* ─── Nav ─── */}
      <nav className="glass-nav shadow-ambient sticky top-0 z-50 flex items-center justify-between px-6 md:px-12 h-16">
        <span className="flex items-center gap-2 text-xl font-bold tracking-tighter text-on-surface">
          <CashuLogo size={28} />
          Cashu
        </span>

        {/* Desktop nav */}
        <div className="hidden md:flex items-center gap-3">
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

        {/* Mobile hamburger */}
        <button
          className="md:hidden p-2 text-on-surface-variant hover:text-on-surface transition-colors"
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
        >
          <span className="material-symbols-outlined text-2xl">
            {mobileMenuOpen ? "close" : "menu"}
          </span>
        </button>
      </nav>

      {/* Mobile menu */}
      {mobileMenuOpen && (
        <div className="md:hidden bg-surface-container-lowest shadow-ambient px-6 py-4 space-y-3 border-b border-outline-variant/10">
          <Link
            href="/login"
            className="block text-sm font-medium text-on-surface-variant hover:text-on-surface transition-colors py-2"
            onClick={() => setMobileMenuOpen(false)}
          >
            {t("landing.nav.login")}
          </Link>
          <Link
            href="/register"
            className="block bg-primary text-primary-foreground text-sm font-semibold px-5 py-2.5 rounded-lg text-center hover:opacity-95 active:scale-[0.98] transition-all"
            onClick={() => setMobileMenuOpen(false)}
          >
            {t("landing.nav.getStarted")}
          </Link>
          <div className="flex items-center gap-3 pt-2">
            <LanguageSwitcher />
            <ThemeToggleCompact />
          </div>
        </div>
      )}

      {/* ─── Hero ─── */}
      <section className="px-6 md:px-12 py-16 md:py-24 lg:py-32">
        <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-16 items-center">
          {/* Text side */}
          <div className="space-y-8">
            <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-surface-container-low text-on-surface-variant text-xs font-semibold tracking-wide">
              <span className="material-symbols-outlined text-sm text-on-tertiary-fixed-variant">
                verified
              </span>
              {t("landing.hero.badge")}
            </div>

            <h1 className="text-5xl md:text-6xl lg:text-7xl font-extrabold tracking-tighter text-on-surface leading-[0.95]">
              {t("landing.hero.title")}
            </h1>

            <p className="text-lg md:text-xl text-on-surface-variant max-w-lg leading-relaxed">
              {t("landing.hero.subtitle")}
            </p>

            <div className="flex items-center gap-4 pt-2">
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

          {/* Stacked preview cards */}
          <div className="hidden lg:block">
            <HeroPreview />
          </div>
        </div>
      </section>

      {/* ─── Trust Strip ─── */}
      <section className="bg-surface-container-low py-12">
        <div className="max-w-4xl mx-auto px-6 flex flex-wrap items-center justify-center gap-8 md:gap-16">
          {trustBadges.map((badge) => (
            <div key={badge.key} className="flex flex-col items-center gap-2.5">
              <div className="w-10 h-10 rounded-xl bg-primary text-primary-foreground flex items-center justify-center">
                <span className="material-symbols-outlined text-lg">{badge.icon}</span>
              </div>
              <span className="text-xs font-bold text-on-surface tracking-wide">
                {t(badge.key)}
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* ─── Feature Deep-Dives ─── */}
      <section className="py-20 md:py-32 px-6 md:px-12">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16 md:mb-24">
            <p className="text-[10px] font-bold uppercase tracking-[0.25em] text-on-surface-variant mb-4">
              {t("landing.features.label")}
            </p>
            <h2 className="text-3xl md:text-4xl font-extrabold tracking-tighter text-on-surface">
              {t("landing.features.title")}
            </h2>
          </div>

          <div className="space-y-20 md:space-y-32">
            {features.map((feature, i) => {
              const Preview = featurePreviews[i];
              const isOdd = i % 2 === 0;
              return (
                <div
                  key={feature.titleKey}
                  className="grid grid-cols-1 md:grid-cols-2 gap-10 md:gap-12 items-center"
                >
                  {/* Text */}
                  <div className={cn(!isOdd && "md:order-2")}>
                    <div className={cn(
                      "w-12 h-12 rounded-xl flex items-center justify-center mb-5",
                      "bg-primary text-primary-foreground"
                    )}>
                      <span className="material-symbols-outlined text-xl">
                        {feature.icon}
                      </span>
                    </div>
                    <h3 className="text-2xl font-bold tracking-tight text-on-surface mb-3">
                      {t(feature.titleKey)}
                    </h3>
                    <p className="text-sm text-on-surface-variant leading-relaxed">
                      {t(feature.detailKey)}
                    </p>
                  </div>
                  {/* Preview */}
                  <div className={cn(!isOdd && "md:order-1")}>
                    <Preview />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ─── How It Works ─── */}
      <section className="py-20 md:py-32 px-6 md:px-12">
        <div className="max-w-4xl mx-auto">
          <div className="text-center mb-16">
            <p className="text-[10px] font-bold uppercase tracking-[0.25em] text-on-surface-variant mb-4">
              {t("landing.howItWorks.label")}
            </p>
            <h2 className="text-3xl md:text-4xl font-extrabold tracking-tighter text-on-surface">
              {t("landing.howItWorks.title")}
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 md:gap-6">
            {steps.map((step, i) => (
              <div key={step.num} className="relative text-center">
                <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-4">
                  {step.num}
                </p>
                <div className="w-14 h-14 rounded-xl bg-primary text-primary-foreground flex items-center justify-center mx-auto mb-4">
                  <span className="material-symbols-outlined text-2xl">{step.icon}</span>
                </div>
                <h3 className="text-lg font-bold text-on-surface mb-2">
                  {t(step.titleKey)}
                </h3>
                <p className="text-sm text-on-surface-variant leading-relaxed max-w-xs mx-auto">
                  {t(step.descKey)}
                </p>
                {/* Connector arrow (desktop only, not on last step) */}
                {i < steps.length - 1 && (
                  <span className="hidden md:block material-symbols-outlined text-on-surface-variant/30 text-xl absolute top-12 -right-3 translate-x-1/2">
                    arrow_forward
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ─── Capabilities Grid ─── */}
      <section className="bg-surface-container-low py-20 md:py-32 px-6 md:px-12">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16">
            <p className="text-[10px] font-bold uppercase tracking-[0.25em] text-on-surface-variant mb-4">
              {t("landing.capabilities.label")}
            </p>
            <h2 className="text-3xl md:text-4xl font-extrabold tracking-tighter text-on-surface">
              {t("landing.capabilities.title")}
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {capabilities.map((cap) => (
              <div
                key={cap.titleKey}
                className="bg-surface-container-lowest rounded-xl shadow-ambient p-6 group hover:bg-surface-container-high/30 transition-all"
              >
                <div className="w-10 h-10 rounded-xl bg-secondary-container text-on-secondary-container flex items-center justify-center mb-4">
                  <span className="material-symbols-outlined text-lg">{cap.icon}</span>
                </div>
                <h3 className="text-sm font-bold text-on-surface mb-1">
                  {t(cap.titleKey)}
                </h3>
                <p className="text-xs text-on-surface-variant leading-relaxed">
                  {t(cap.descKey)}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ─── CTA ─── */}
      <section className="px-6 md:px-12 py-20 md:py-32">
        <div className="max-w-3xl mx-auto text-center bg-gradient-to-br from-primary-container to-[#0b1c30] dark:to-[#0a1220] rounded-2xl p-12 md:p-16 shadow-xl shadow-primary/10 relative overflow-hidden">
          {/* Decorative glow */}
          <div className="absolute top-0 right-0 w-64 h-64 bg-tertiary-fixed/5 rounded-full blur-3xl pointer-events-none" />

          <div className="relative z-10">
            <h2 className="text-2xl md:text-3xl font-extrabold tracking-tighter text-on-primary-container mb-4">
              {t("landing.cta.title")}
            </h2>
            <p className="text-sm text-on-primary-container/70 mb-8 max-w-md mx-auto">
              {t("landing.cta.subtitle")}
            </p>
            <Link
              href="/register"
              className="inline-flex items-center gap-2 bg-white text-primary-container font-bold text-sm px-8 py-4 rounded-lg hover:opacity-95 active:scale-[0.98] transition-all"
            >
              {t("landing.cta.button")}
              <span className="material-symbols-outlined text-lg">
                arrow_forward
              </span>
            </Link>
          </div>
        </div>
      </section>

      {/* ─── Footer ─── */}
      <footer className="bg-surface-container-low px-6 md:px-12 pt-12 pb-8">
        <div className="max-w-5xl mx-auto">
          <div className="mb-8">
            <span className="flex items-center gap-2 text-xl font-bold tracking-tighter text-on-surface">
              <CashuLogo size={28} />
              Cashu
            </span>
            <p className="text-xs text-on-surface-variant mt-1 max-w-xs">
              {t("landing.footer.tagline")}
            </p>
          </div>
          <div className="flex items-center justify-between pt-6">
            <div className="flex items-center gap-4">
              <span className="text-sm text-on-surface-variant">
                {t("landing.footer.copy", { year: new Date().getFullYear() })}
              </span>
              <a href="/privacy" className="text-xs text-on-surface-variant hover:text-on-surface transition-colors">
                {t("landing.footer.privacyPolicy")}
              </a>
              <a href="/terms" className="text-xs text-on-surface-variant hover:text-on-surface transition-colors">
                {t("landing.footer.terms")}
              </a>
            </div>
            <div className="flex items-center gap-4">
              <LanguageSwitcher />
              <ThemeToggleCompact />
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
