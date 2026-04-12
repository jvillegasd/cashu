"use client";

import { Suspense, useState, useCallback } from "react";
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
import { useBudgetPeriods } from "@/hooks/use-budget-periods";
import { findCurrentPeriod, getAdjacentPeriod, formatPeriodLabel } from "@/lib/period-utils";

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
  const { settings } = useSettings();
  const isMonthly = settings.budgetPeriodType === "monthly";

  // Period-aware state: selectedPeriodStart is user-driven; null means "use current"
  const [activeYear, setActiveYear] = useState(() => new Date().getFullYear());
  const { data: periods } = useBudgetPeriods(activeYear);
  const [selectedPeriodStart, setSelectedPeriodStart] = useState<string | null>(null);

  // Derive active period: user selection > URL param > current > first
  const urlPeriod = (() => {
    const urlMonth = searchParams.get("month");
    if (!urlMonth || !periods) return undefined;
    const parsed = parse(urlMonth, "yyyy-MM", new Date());
    if (isNaN(parsed.getTime())) return undefined;
    const refStr = format(parsed, "yyyy-MM-dd");
    return periods.find((p) => p.periodStart <= refStr && p.periodEnd >= refStr);
  })();

  const activePeriod = (selectedPeriodStart ? periods?.find((p) => p.periodStart === selectedPeriodStart) : undefined)
    ?? urlPeriod
    ?? (periods ? findCurrentPeriod(periods) : undefined)
    ?? (periods && periods.length > 0 ? periods[0] : undefined);

  const month = activePeriod ? parseISO(activePeriod.periodStart) : parseMonthParam(searchParams.get("month"));
  const monthParam = format(month, "yyyy-MM");

  function setMonth(next: Date) {
    const value = format(next, "yyyy-MM");
    router.replace(`/dashboard?month=${value}`, { scroll: false });
    // Also update period state
    if (periods) {
      const sel = format(next, "yyyy-MM-dd");
      const match = periods.find((p) => p.periodStart <= sel && p.periodEnd >= sel);
      if (match) { setSelectedPeriodStart(match.periodStart); return; }
    }
    setSelectedPeriodStart(format(startOfMonth(next), "yyyy-MM-dd"));
    const yr = next.getFullYear();
    if (yr !== activeYear) setActiveYear(yr);
  }

  const prevPeriod = useCallback(() => {
    if (!periods || !activePeriod) return;
    const prev = getAdjacentPeriod(periods, activePeriod.periodStart, -1);
    if (prev) {
      setSelectedPeriodStart(prev.periodStart);
      const yr = parseInt(prev.periodStart.slice(0, 4), 10);
      if (yr !== activeYear) setActiveYear(yr);
      router.replace(`/dashboard?month=${format(parseISO(prev.periodStart), "yyyy-MM")}`, { scroll: false });
    }
  }, [periods, activePeriod, activeYear, router]);

  const nextPeriod = useCallback(() => {
    if (!periods || !activePeriod) return;
    const next = getAdjacentPeriod(periods, activePeriod.periodStart, 1);
    if (next) {
      setSelectedPeriodStart(next.periodStart);
      const yr = parseInt(next.periodStart.slice(0, 4), 10);
      if (yr !== activeYear) setActiveYear(yr);
      router.replace(`/dashboard?month=${format(parseISO(next.periodStart), "yyyy-MM")}`, { scroll: false });
    }
  }, [periods, activePeriod, activeYear, router]);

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
            label={!isMonthly && activePeriod ? formatPeriodLabel(activePeriod, settings.budgetPeriodType) : undefined}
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
