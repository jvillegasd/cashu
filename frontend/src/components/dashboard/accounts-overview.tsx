"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import Link from "next/link";
import { useAccountGroups } from "@/hooks/use-accounts";
import { usePeriodSummary } from "@/hooks/use-dashboard";
import { useSettings } from "@/providers/user-settings-provider";
import { TrendBadge } from "@/components/shared/trend-badge";
import { formatCurrency } from "@/lib/currency";

export function AccountsOverview({ month }: { month?: string }) {
  const { t } = useTranslation();
  const { settings } = useSettings();
  const { data: accountGroups, isLoading } = useAccountGroups();
  const { data: summary } = usePeriodSummary(month);
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const pc = settings.primaryCurrency;
  const locale = settings.currencyLocale;

  const toggle = (label: string) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(label)) next.delete(label);
      else next.add(label);
      return next;
    });
  };

  if (isLoading || !accountGroups) {
    return (
      <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6 animate-pulse">
        <div className="h-4 bg-surface-container-low rounded w-24 mb-6" />
        <div className="space-y-3">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-6 bg-surface-container-low rounded" />
          ))}
        </div>
      </section>
    );
  }

  if (accountGroups.length === 0) {
    return (
      <section className="bg-surface-container-lowest shadow-ambient rounded-xl overflow-hidden" data-testid="accounts-overview-empty">
        <div className="p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
              {t("dashboard.accountsOverview.title")}
            </h2>
            <Link href="/accounts" className="text-[10px] font-bold uppercase text-primary">
              {t("dashboard.accountsOverview.manage")}
            </Link>
          </div>
          <div className="flex flex-col items-center justify-center py-8 text-center">
            <span className="material-symbols-outlined text-3xl text-on-surface-variant/40 mb-3">
              account_balance
            </span>
            <p className="text-sm font-medium text-on-surface-variant mb-1">{t("dashboard.accountsOverview.emptyTitle")}</p>
            <p className="text-xs text-on-surface-variant/60 max-w-[200px]">
              {t("dashboard.accountsOverview.emptyDescription")}
            </p>
          </div>
        </div>
        <div className="bg-primary-container p-6 text-on-primary-container">
          <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-on-primary-container/60 mb-1">
            {t("dashboard.accountsOverview.estNetWorth")}
          </p>
          <div className="flex items-center justify-between">
            <span className="text-2xl font-black tracking-tight">
              {formatCurrency(0)}
            </span>
            <div className="bg-on-primary-container/10 text-on-primary-container/40 px-2 py-1 text-[10px] font-bold flex items-center gap-1 rounded">
              <span className="material-symbols-outlined text-xs">trending_flat</span>
              --%
            </div>
          </div>
        </div>
      </section>
    );
  }

  // A foreign-currency account with no stored rate returns convertedBalance = null.
  // Summing a.balance as a fallback would mix currencies into the net worth total,
  // so instead we skip unconvertible accounts and flag the display when any exist.
  const hasUnconvertible = accountGroups.some((group) =>
    group.accounts.some(
      (a) => a.currency !== pc && a.convertedBalance == null
    )
  );
  const accountInPrimary = (a: { currency: string; balance: number; convertedBalance: number | null }) =>
    a.currency === pc ? a.balance : a.convertedBalance;
  const netWorth = accountGroups.reduce(
    (sum, group) =>
      sum +
      group.accounts.reduce((s, a) => s + (accountInPrimary(a) ?? 0), 0),
    0
  );
  // Approximate previous net worth: current net worth minus this month's net change
  const prevNetWorth = summary ? netWorth - summary.currentNet : 0;

  return (
    <section className="bg-surface-container-lowest shadow-ambient rounded-xl overflow-hidden">
      <div className="p-6">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
            {t("dashboard.accountsOverview.title")}
          </h2>
          <Link href="/accounts" className="text-[10px] font-bold uppercase text-primary">
            {t("dashboard.accountsOverview.manage")}
          </Link>
        </div>
        <div className="space-y-1">
          {accountGroups.map((group, i) => {
            const groupTotal = group.accounts.reduce(
              (s, a) => s + (accountInPrimary(a) ?? 0),
              0
            );
            const isExpanded = expanded.has(group.label);

            return (
              <div key={group.label}>
                {/* Group row */}
                <div
                  onClick={() => toggle(group.label)}
                  className={`flex justify-between items-center py-2.5 cursor-pointer ${
                    i < accountGroups.length - 1 && !isExpanded
                      ? "border-b border-outline-variant/15"
                      : ""
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <span className="material-symbols-outlined text-on-surface-variant text-sm transition-transform duration-200"
                      style={{ transform: isExpanded ? "rotate(90deg)" : "rotate(0deg)" }}
                    >
                      arrow_right
                    </span>
                    <span className="text-sm font-medium">{group.label}</span>
                  </div>
                  <span
                    className={`text-sm font-bold ${
                      groupTotal < 0 ? "text-error" : ""
                    }`}
                  >
                    {formatCurrency(groupTotal, pc, locale)}
                  </span>
                </div>

                {/* Expanded accounts */}
                {isExpanded && (
                  <div className={`pl-7 pb-2 space-y-1 ${
                    i < accountGroups.length - 1
                      ? "border-b border-outline-variant/15"
                      : ""
                  }`}>
                    {group.accounts.map((account) => (
                      <div
                        key={account.id}
                        className="flex justify-between items-center py-1.5"
                      >
                        <span className="text-xs text-on-surface-variant">
                          {account.name}
                        </span>
                        <span
                          className={`text-xs font-semibold ${
                            account.balance < 0 ? "text-error" : ""
                          }`}
                        >
                          {formatCurrency(account.balance, account.currency, locale)}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
      {/* Net Worth footer */}
      <div className="bg-primary-container p-6 text-on-primary-container">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-on-primary-container/60 mb-1">
          {t("dashboard.accountsOverview.estNetWorth")}
        </p>
        <div className="flex items-center justify-between">
          <span className="text-2xl font-black tracking-tight">
            {formatCurrency(netWorth, pc, locale)}
          </span>
          <TrendBadge current={netWorth} previous={prevNetWorth} variant="light" />
        </div>
        {hasUnconvertible && (
          <p className="text-[10px] text-on-primary-container/60 mt-2">
            {t("dashboard.accountsOverview.unconvertibleWarning", {
              defaultValue:
                "Some accounts could not be converted and are excluded from this total.",
            })}
          </p>
        )}
      </div>
    </section>
  );
}
