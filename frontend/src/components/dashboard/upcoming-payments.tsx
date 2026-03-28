"use client";

import { useTranslation } from "react-i18next";
import Link from "next/link";
import { useUpcomingPayments } from "@/hooks/use-dashboard";
import { formatCurrency } from "@/lib/currency";
import { format } from "date-fns";

export function UpcomingPayments() {
  const { t } = useTranslation();
  const { data: upcomingPayments, isLoading } = useUpcomingPayments();

  if (isLoading || !upcomingPayments) {
    return (
      <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6 animate-pulse">
        <div className="h-4 bg-surface-container-low rounded w-24 mb-8" />
        <div className="space-y-6">
          {[...Array(3)].map((_, i) => (
            <div key={i} className="flex gap-4">
              <div className="w-12 h-12 bg-surface-container-low rounded" />
              <div className="flex-1 space-y-2">
                <div className="h-4 bg-surface-container-low rounded w-32" />
                <div className="h-3 bg-surface-container-low rounded w-20" />
              </div>
            </div>
          ))}
        </div>
      </section>
    );
  }
  if (upcomingPayments.length === 0) {
    return (
      <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6" data-testid="upcoming-payments-empty">
        <div className="flex items-center justify-between mb-8">
          <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
            {t("dashboard.upcoming.title")}
          </h2>
          <span className="material-symbols-outlined text-on-surface-variant">
            calendar_month
          </span>
        </div>
        <div className="flex flex-col items-center justify-center py-8 text-center">
          <span className="material-symbols-outlined text-3xl text-on-surface-variant/40 mb-3">
            event_available
          </span>
          <p className="text-sm font-medium text-on-surface-variant mb-1">{t("dashboard.upcoming.emptyTitle")}</p>
          <p className="text-xs text-on-surface-variant/60 max-w-[200px]">
            {t("dashboard.upcoming.emptyDescription")}
          </p>
        </div>
        <Link
          href="/recurrent"
          className="block w-full mt-6 py-3 text-[10px] font-black uppercase tracking-widest border border-primary text-primary hover:bg-primary hover:text-on-primary transition-all rounded text-center"
        >
          {t("dashboard.upcoming.manageRecurrent")}
        </Link>
      </section>
    );
  }

  return (
    <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6">
      <div className="flex items-center justify-between mb-8">
        <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
          {t("dashboard.upcoming.title")}
        </h2>
        <span className="material-symbols-outlined text-on-surface-variant">
          calendar_month
        </span>
      </div>
      <div className="space-y-8">
        {upcomingPayments.map((payment) => {
          const date = new Date(payment.date);
          return (
            <div
              key={payment.id}
              className="flex gap-4 group cursor-pointer"
            >
              <div
                className={`flex flex-col items-center justify-center w-12 h-12 rounded ${
                  payment.isIncome
                    ? "bg-tertiary-fixed text-on-tertiary-fixed"
                    : "border border-outline-variant/30 bg-surface-container-low"
                }`}
              >
                <span
                  className={`text-[9px] font-black uppercase ${
                    payment.isIncome ? "opacity-80" : "text-on-surface-variant"
                  }`}
                >
                  {format(date, "MMM")}
                </span>
                <span className="text-sm font-black">
                  {format(date, "dd")}
                </span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-bold truncate">{payment.name}</p>
                <div className="flex justify-between items-baseline mt-0.5">
                  <span className="text-[10px] font-bold text-on-surface-variant uppercase">
                    {payment.label}
                  </span>
                  <span
                    className={`text-sm font-black ${
                      payment.isIncome ? "text-on-tertiary-fixed-variant" : "text-error"
                    }`}
                  >
                    {formatCurrency(payment.amount)}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
      <Link
        href="/transactions"
        className="block w-full mt-10 py-3 text-[10px] font-black uppercase tracking-widest border border-primary text-primary hover:bg-primary hover:text-on-primary transition-all rounded text-center"
      >
        {t("dashboard.upcoming.fullSchedule")}
      </Link>
    </section>
  );
}
