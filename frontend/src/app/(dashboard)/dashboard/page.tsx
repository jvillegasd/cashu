"use client";

import { useTranslation } from "react-i18next";
import { format, startOfMonth, endOfMonth } from "date-fns";
import { PageHeader } from "@/components/layout/page-header";
import { PeriodSummaryCard } from "@/components/dashboard/period-summary";
import { AccountsOverview } from "@/components/dashboard/accounts-overview";
import { SpendingBreakdown } from "@/components/dashboard/spending-breakdown";
import { UpcomingPayments } from "@/components/dashboard/upcoming-payments";

export default function DashboardPage() {
  const { t } = useTranslation();
  const now = new Date();
  const monthStart = format(startOfMonth(now), "MMMM d");
  const monthEnd = format(endOfMonth(now), "MMMM d, yyyy");

  return (
    <div className="max-w-[1600px] mx-auto">
      <PageHeader
        title={t("dashboard.title")}
        subtitle={`${monthStart} - ${monthEnd}`}
      />
      <div className="grid grid-cols-12 gap-8">
        {/* Left column: Summary & Accounts */}
        <div className="col-span-12 lg:col-span-3 space-y-8">
          <PeriodSummaryCard />
          <AccountsOverview />
        </div>

        {/* Center column: Spending Breakdown */}
        <div className="col-span-12 lg:col-span-6">
          <SpendingBreakdown />
        </div>

        {/* Right column: Upcoming */}
        <div className="col-span-12 lg:col-span-3">
          <UpcomingPayments />
        </div>
      </div>
    </div>
  );
}
