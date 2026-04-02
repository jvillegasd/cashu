"use client";

import { Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useTranslation } from "react-i18next";
import { format, startOfMonth, addMonths, subMonths, parse } from "date-fns";
import { PageHeader } from "@/components/layout/page-header";
import { MonthNavigator } from "@/components/shared/month-navigator";
import { PeriodSummaryCard } from "@/components/dashboard/period-summary";
import { AccountsOverview } from "@/components/dashboard/accounts-overview";
import { SpendingBreakdown } from "@/components/dashboard/spending-breakdown";
import { UpcomingPayments } from "@/components/dashboard/upcoming-payments";

function parseMonthParam(value: string | null): Date {
  if (value) {
    const parsed = parse(value, "yyyy-MM", new Date());
    if (!isNaN(parsed.getTime())) return startOfMonth(parsed);
  }
  return startOfMonth(new Date());
}

function DashboardContent() {
  const { t } = useTranslation();
  const router = useRouter();
  const searchParams = useSearchParams();
  const month = parseMonthParam(searchParams.get("month"));

  function setMonth(next: Date) {
    const value = format(next, "yyyy-MM");
    router.replace(`/dashboard?month=${value}`, { scroll: false });
  }

  const monthParam = format(month, "yyyy-MM");

  return (
    <div className="max-w-[1600px] mx-auto">
      <PageHeader
        title={t("dashboard.title")}
        subtitle={
          <MonthNavigator
            month={month}
            onPrev={() => setMonth(subMonths(month, 1))}
            onNext={() => setMonth(addMonths(month, 1))}
            onSelect={setMonth}
          />
        }
      />
      <div className="grid grid-cols-12 gap-8">
        <div className="col-span-12 lg:col-span-3 space-y-8">
          <PeriodSummaryCard month={monthParam} />
          <AccountsOverview month={monthParam} />
        </div>
        <div className="col-span-12 lg:col-span-6">
          <SpendingBreakdown month={monthParam} />
        </div>
        <div className="col-span-12 lg:col-span-3">
          <UpcomingPayments />
        </div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <Suspense>
      <DashboardContent />
    </Suspense>
  );
}
