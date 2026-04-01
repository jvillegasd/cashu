"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { usePeriodSummary, useSpendingBreakdown } from "@/hooks/use-dashboard";
import { formatCurrency } from "@/lib/currency";
import type { SpendingBreakdown as BreakdownItem } from "@/types";

function BarSegment({ item, color, total }: { item: BreakdownItem; color: string; total: number }) {
  const [hover, setHover] = useState(false);
  return (
    <div
      className={`h-full ${color} relative`}
      style={{ width: `${total > 0 ? (item.actual / total) * 100 : 0}%` }}
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
    >
      {hover && (
        <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 z-50 pointer-events-none">
          <div className="bg-on-surface text-surface-container-lowest rounded-lg px-3 py-2 shadow-lg whitespace-nowrap text-center">
            <p className="text-[11px] font-bold">{item.category}</p>
            <p className="text-[11px] font-medium opacity-80">
              {formatCurrency(item.actual)} · {item.percentTotal}%
            </p>
          </div>
          <div className="w-2 h-2 bg-on-surface rotate-45 mx-auto -mt-1" />
        </div>
      )}
    </div>
  );
}


export function SpendingBreakdown({ month }: { month?: string }) {
  const { t } = useTranslation();
  const { data: summary } = usePeriodSummary(month);
  const { data: breakdown, isLoading } = useSpendingBreakdown(month);

  if (isLoading || !summary || !breakdown) {
    return (
      <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 h-full animate-pulse">
        <div className="h-4 bg-surface-container-low rounded w-40 mb-10" />
        <div className="space-y-4">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="h-6 bg-surface-container-low rounded" />
          ))}
        </div>
      </section>
    );
  }

  const data = summary;
  const incomeBreakdown = breakdown.income;
  const expenseBreakdown = breakdown.expenses;
  const totalExpenses = data.expensesRecurring + data.expensesOther;
  const totalIncome = data.incomeEarned;

  const incomeBarColors = ["bg-tertiary-fixed", "bg-[#34d399]", "bg-[#a78bfa]", "bg-[#60a5fa]", "bg-tertiary-fixed/50"];
  const expenseBarColors = ["bg-primary", "bg-error/70", "bg-[#f59e0b]", "bg-secondary-container", "bg-primary/50"];

  if (incomeBreakdown.length === 0 && expenseBreakdown.length === 0) {
    return (
      <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 h-full flex flex-col" data-testid="spending-breakdown-empty">
        <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-10">
          {t("dashboard.spendingBreakdown.title")}
        </h2>
        <div className="flex-1 flex flex-col items-center justify-center text-center">
          <div className="w-16 h-16 bg-surface-container-low rounded-xl flex items-center justify-center mb-6">
            <span className="material-symbols-outlined text-3xl text-on-surface-variant/50">
              bar_chart
            </span>
          </div>
          <h3 className="text-lg font-bold text-on-surface mb-2">{t("dashboard.spendingBreakdown.emptyTitle")}</h3>
          <p className="text-sm text-on-surface-variant max-w-sm">
            {t("dashboard.spendingBreakdown.emptyDescription")}
          </p>
        </div>
      </section>
    );
  }

  return (
    <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 h-full">
      <div className="mb-10">
        <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
          {t("dashboard.spendingBreakdown.title")}
        </h2>
      </div>

      {/* Main stacked bars */}
      <div className="space-y-8 mb-12">
        {/* Income bar */}
        <div>
          <div className="flex justify-between items-end mb-3">
            <span className="text-xs font-black uppercase text-on-tertiary-fixed-variant">
              {t("common.income")}
            </span>
            <div className="text-right">
              <span className="text-xl font-black">
                {formatCurrency(data.incomeEarned)}
              </span>
              <span className="text-xs font-bold text-on-surface-variant">
                {" "}
                / {formatCurrency(data.incomeProjected)}
              </span>
            </div>
          </div>
          <div className="w-full h-8 bg-surface-container-low rounded-sm flex overflow-visible relative">
            {incomeBreakdown.length > 0 ? incomeBreakdown.map((item, idx) => (
              <BarSegment
                key={item.category}
                item={item}
                color={incomeBarColors[idx % incomeBarColors.length]}
                total={totalIncome}
              />
            )) : (
              <div className="h-full bg-tertiary-fixed/25 w-full" />
            )}
          </div>
        </div>

        {/* Expenses bar */}
        <div>
          <div className="flex justify-between items-end mb-3">
            <span className="text-xs font-black uppercase text-error">
              {t("common.expenses")}
            </span>
            <div className="text-right">
              <span className="text-xl font-black">
                {formatCurrency(totalExpenses)}
              </span>
            </div>
          </div>
          <div className="w-full h-8 bg-surface-container-low rounded-sm flex overflow-visible relative">
            {expenseBreakdown.length > 0 ? expenseBreakdown.map((item, idx) => (
              <BarSegment
                key={item.category}
                item={item}
                color={expenseBarColors[idx % expenseBarColors.length]}
                total={totalExpenses}
              />
            )) : (
              <div className="h-full bg-primary/25 w-full" />
            )}
          </div>
        </div>
      </div>

      {/* Hierarchical breakdown */}
      <div className="space-y-10">
        {/* Income categories */}
        <div>
          <div className="grid grid-cols-12 gap-4 text-[10px] font-black uppercase tracking-widest text-on-surface-variant mb-4 pb-2 border-b border-outline-variant/15">
            <div className="col-span-6">{t("dashboard.spendingBreakdown.incomeCategory")}</div>
            <div className="col-span-2 text-right">{t("dashboard.spendingBreakdown.actual")}</div>
            <div className="col-span-2 text-right">{t("dashboard.spendingBreakdown.projected")}</div>
            <div className="col-span-2 text-right">{t("dashboard.spendingBreakdown.percentTotal")}</div>
          </div>
          <div className="space-y-6">
            {incomeBreakdown.map((item, idx) => {
              const color = incomeBarColors[idx % incomeBarColors.length];
              return (
              <div key={item.category} className="grid grid-cols-12 gap-4 items-center">
                <div className="col-span-6">
                  <div className="flex items-center gap-3">
                    <div className={`w-2.5 h-2.5 rounded-full shrink-0 ${color}`} />
                    <span className="text-xs font-bold">{item.category}</span>
                  </div>
                </div>
                <div className="col-span-2 text-right text-xs font-bold">
                  {formatCurrency(item.actual)}
                </div>
                <div className="col-span-2 text-right text-xs font-medium text-on-surface-variant">
                  {formatCurrency(item.budgeted)}
                </div>
                <div className="col-span-2 text-right text-xs font-medium text-on-surface-variant">
                  {item.percentTotal}%
                </div>
              </div>
              );
            })}
          </div>
        </div>

        {/* Expense categories */}
        <div>
          <div className="grid grid-cols-12 gap-4 text-[10px] font-black uppercase tracking-widest text-on-surface-variant mb-4 pb-2 border-b border-outline-variant/15">
            <div className="col-span-6">{t("dashboard.spendingBreakdown.expenseCategory")}</div>
            <div className="col-span-2 text-right">{t("dashboard.spendingBreakdown.actual")}</div>
            <div className="col-span-2 text-right">{t("dashboard.spendingBreakdown.budget")}</div>
            <div className="col-span-2 text-right">{t("dashboard.spendingBreakdown.percentTotal")}</div>
          </div>
          <div className="space-y-6">
            {expenseBreakdown.map((item, idx) => {
              const color = expenseBarColors[idx % expenseBarColors.length];
              return (
              <div key={item.category} className="grid grid-cols-12 gap-4 items-center">
                <div className="col-span-6">
                  <div className="flex items-center gap-3">
                    <div className={`w-2.5 h-2.5 rounded-full shrink-0 ${color}`} />
                    <span className="text-xs font-bold">{item.category}</span>
                  </div>
                </div>
                <div className="col-span-2 text-right text-xs font-bold">
                  {formatCurrency(item.actual)}
                </div>
                <div className="col-span-2 text-right text-xs font-medium text-on-surface-variant">
                  {formatCurrency(item.budgeted)}
                </div>
                <div className="col-span-2 text-right text-xs font-medium text-on-surface-variant">
                  {item.percentTotal}%
                </div>
              </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
