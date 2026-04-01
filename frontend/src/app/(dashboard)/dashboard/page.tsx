"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { format, startOfMonth, addMonths, subMonths } from "date-fns";
import { PageHeader } from "@/components/layout/page-header";
import { MonthNavigator } from "@/components/shared/month-navigator";
import { PeriodSummaryCard } from "@/components/dashboard/period-summary";
import { AccountsOverview } from "@/components/dashboard/accounts-overview";
import { SpendingBreakdown } from "@/components/dashboard/spending-breakdown";
import { UpcomingPayments } from "@/components/dashboard/upcoming-payments";

export default function DashboardPage() {
  const { t } = useTranslation();
  const [month, setMonth] = useState(() => startOfMonth(new Date()));

  const monthParam = format(month, "yyyy-MM");
  return (
    <div className="max-w-[1600px] mx-auto">
      <PageHeader
        title={t("dashboard.title")}
        subtitle={
          <MonthNavigator
            month={month}
            onPrev={() => setMonth((m) => subMonths(m, 1))}
            onNext={() => setMonth((m) => addMonths(m, 1))}
            onSelect={setMonth}
          />
        }
      />
      <div className="grid grid-cols-12 gap-8">
        {/* Left column: Summary & Accounts */}
        <div className="col-span-12 lg:col-span-3 space-y-8">
          <PeriodSummaryCard month={monthParam} />
          <AccountsOverview month={monthParam} />
        </div>

        {/* Center column: Spending Breakdown */}
        <div className="col-span-12 lg:col-span-6">
          <SpendingBreakdown month={monthParam} />
        </div>

        {/* Right column: Upcoming */}
        <div className="col-span-12 lg:col-span-3">
          <UpcomingPayments />
        </div>
      </div>
    </div>
  );
}
