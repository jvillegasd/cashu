"use client";

import { useTranslation } from "react-i18next";
import { usePeriodSummary } from "@/hooks/use-dashboard";
import { formatCurrency } from "@/lib/currency";

export function PeriodSummaryCard({ month }: { month?: string }) {
  const { t } = useTranslation();
  const { data, isLoading } = usePeriodSummary(month);

  const isEmpty = data && data.incomeEarned === 0 && data.incomeProjected === 0 &&
    data.expensesRecurring === 0 && data.expensesOther === 0 &&
    data.currentNet === 0 && data.projectedNet === 0;

  if (isLoading || !data) {
    return (
      <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6 animate-pulse">
        <div className="h-4 bg-surface-container-low rounded w-32 mb-6" />
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-4 bg-surface-container-low rounded" />
          ))}
        </div>
      </section>
    );
  }

  if (isEmpty) {
    return (
      <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6" data-testid="period-summary-empty">
        <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-6 pb-2 border-b border-outline-variant/50">
          {t("dashboard.periodSummary.title")}
        </h2>
        <div className="flex flex-col items-center justify-center py-8 text-center">
          <span className="material-symbols-outlined text-3xl text-on-surface-variant/40 mb-3">
            query_stats
          </span>
          <p className="text-sm font-medium text-on-surface-variant mb-1">{t("dashboard.periodSummary.emptyTitle")}</p>
          <p className="text-xs text-on-surface-variant/60 max-w-[200px]">
            {t("dashboard.periodSummary.emptyDescription")}
          </p>
        </div>
      </section>
    );
  }

  return (
    <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6">
      <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-6 pb-2 border-b border-outline-variant/50">
        {t("dashboard.periodSummary.title")}
      </h2>
      <div className="space-y-6">
        {/* Income */}
        <div>
          <div className="flex justify-between items-center mb-4">
            <span className="text-xs font-bold uppercase text-on-surface">
              {t("dashboard.periodSummary.income")}
            </span>
            <span className="text-xs font-bold text-on-tertiary-fixed-variant">
              {formatCurrency(data.incomeProjected)}
            </span>
          </div>
          <ul className="space-y-3">
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">{t("dashboard.periodSummary.earned")}</span>
              <span className="font-medium">
                {formatCurrency(data.incomeEarned)}
              </span>
            </li>
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">{t("dashboard.periodSummary.projected")}</span>
              <span className="font-medium">
                {formatCurrency(data.incomeProjected)}
              </span>
            </li>
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">{t("dashboard.periodSummary.remaining")}</span>
              <span className="font-medium text-on-surface-variant">
                {formatCurrency(data.incomeRemaining)}
              </span>
            </li>
          </ul>
        </div>
        {/* Expenses */}
        <div>
          <div className="flex justify-between items-center mb-4">
            <span className="text-xs font-bold uppercase text-on-surface">
              {t("dashboard.periodSummary.expenses")}
            </span>
            <span className="text-xs font-bold text-error">
              {formatCurrency(data.expensesRecurring + data.expensesOther)}
            </span>
          </div>
          <ul className="space-y-3">
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">{t("dashboard.periodSummary.recurring")}</span>
              <span className="font-medium">
                {formatCurrency(data.expensesRecurring)}
              </span>
            </li>
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">{t("dashboard.periodSummary.other")}</span>
              <span className="font-medium">
                {formatCurrency(data.expensesOther)}
              </span>
            </li>
          </ul>
        </div>
      </div>
      {/* Net */}
      <div className="mt-8 pt-6 border-t border-outline-variant/50 space-y-3">
        <div className="flex justify-between items-center">
          <span className="text-xs font-bold uppercase text-on-surface-variant">
            {t("dashboard.periodSummary.currentNet")}
          </span>
          <span className={`text-lg font-black ${data.currentNet >= 0 ? "text-on-tertiary-fixed-variant" : "text-error"}`}>
            {data.currentNet >= 0 ? "+" : ""}{formatCurrency(data.currentNet)}
          </span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-xs font-bold uppercase text-on-surface-variant">
            {t("dashboard.periodSummary.projectedNet")}
          </span>
          <span className={`text-sm font-bold ${data.projectedNet >= 0 ? "" : "text-error"}`}>
            {data.projectedNet >= 0 ? "+" : ""}{formatCurrency(data.projectedNet)}
          </span>
        </div>
      </div>
    </section>
  );
}
