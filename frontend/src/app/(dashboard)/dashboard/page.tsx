"use client";

import { Suspense, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useTranslation } from "react-i18next";
import { format, startOfMonth, parse, parseISO } from "date-fns";
import { PageHeader } from "@/components/layout/page-header";
import { MonthNavigator } from "@/components/shared/month-navigator";
import { PeriodSummaryCard } from "@/components/dashboard/period-summary";
import { AccountsOverview } from "@/components/dashboard/accounts-overview";
import { SpendingBreakdown } from "@/components/dashboard/spending-breakdown";
import { UpcomingPayments } from "@/components/dashboard/upcoming-payments";
import { useSettings } from "@/providers/user-settings-provider";
import { useBudgetPeriodsWindow } from "@/hooks/use-budget-periods";
import { findCurrentPeriod, getAdjacentPeriod, formatPeriodLabel } from "@/lib/period-utils";

function parseMonthParam(value: string | null): Date {
  if (!value) return startOfMonth(new Date());
  // Accept both YYYY-MM-DD and YYYY-MM
  if (value.length === 10) return parseISO(value);
  const parsed = parse(value, "yyyy-MM", new Date());
  if (!isNaN(parsed.getTime())) return startOfMonth(parsed);
  return startOfMonth(new Date());
}

function DashboardContent() {
  const { t } = useTranslation();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { settings } = useSettings();
  const isMonthly = settings.budgetPeriodType === "monthly" && (settings.budgetPeriodInterval ?? 1) === 1;

  // Period-aware state with 3-year window for smooth year-boundary navigation
  const [activeYear, setActiveYear] = useState(() => new Date().getFullYear());
  const periods = useBudgetPeriodsWindow(activeYear);
  const [selectedPeriodStart, setSelectedPeriodStart] = useState<string | null>(null);

  // Derive active period: user selection > URL param > current > first
  const urlPeriod = (() => {
    const urlParam = searchParams.get("period") ?? searchParams.get("month");
    if (!urlParam || periods.length === 0) return undefined;
    const parsed = parseMonthParam(urlParam);
    const refStr = format(parsed, "yyyy-MM-dd");
    return periods.find((p) => p.periodStart <= refStr && p.periodEnd >= refStr);
  })();

  const activePeriod = (selectedPeriodStart ? periods.find((p) => p.periodStart === selectedPeriodStart) : undefined)
    ?? urlPeriod
    ?? findCurrentPeriod(periods)
    ?? (periods.length > 0 ? periods[0] : undefined);

  const month = activePeriod ? parseISO(activePeriod.periodStart) : parseMonthParam(searchParams.get("period") ?? searchParams.get("month"));
  // Send full YYYY-MM-DD so the backend resolves the correct period
  const monthParam = activePeriod ? activePeriod.periodStart : format(month, "yyyy-MM-dd");

  function navigate(periodStart: string) {
    setSelectedPeriodStart(periodStart);
    const yr = parseInt(periodStart.slice(0, 4), 10);
    if (yr !== activeYear) setActiveYear(yr);
    router.replace(`/dashboard?period=${periodStart}`, { scroll: false });
  }

  function setMonth(next: Date) {
    const sel = format(next, "yyyy-MM-dd");
    if (periods.length > 0) {
      const match = periods.find((p) => p.periodStart <= sel && p.periodEnd >= sel);
      if (match) { navigate(match.periodStart); return; }
    }
    navigate(format(startOfMonth(next), "yyyy-MM-dd"));
  }

  function prevPeriod() {
    if (periods.length === 0 || !activePeriod) return;
    const prev = getAdjacentPeriod(periods, activePeriod.periodStart, -1);
    if (prev) navigate(prev.periodStart);
  }

  function nextPeriod() {
    if (periods.length === 0 || !activePeriod) return;
    const next = getAdjacentPeriod(periods, activePeriod.periodStart, 1);
    if (next) navigate(next.periodStart);
  }

  return (
    <div className="max-w-[1600px] mx-auto">
      <PageHeader
        title={t("dashboard.title")}
        subtitle={
          <MonthNavigator
            month={month}
            onPrev={prevPeriod}
            onNext={nextPeriod}
            onSelect={setMonth}
            label={!isMonthly && activePeriod ? formatPeriodLabel(activePeriod, settings.budgetPeriodType, settings.budgetPeriodInterval) : undefined}
            periods={!isMonthly ? periods : undefined}
            periodType={settings.budgetPeriodType}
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
