import { format, parseISO } from "date-fns";
import type { BudgetPeriodType } from "@/types";

export interface BudgetPeriod {
  periodStart: string; // "YYYY-MM-DD"
  periodEnd: string; // "YYYY-MM-DD"
}

/** Format a period for display.
 *  Single month → "April 2026".
 *  Multi-month  → "Jan – Mar 2026" or "Nov 2025 – Jan 2026".
 *  Days-based   → "Apr 1 – Apr 14, 2026". */
export function formatPeriodLabel(
  period: BudgetPeriod,
  periodType: BudgetPeriodType,
  interval?: number,
): string {
  const start = parseISO(period.periodStart);
  const end = parseISO(period.periodEnd);

  if (periodType === "monthly") {
    if (!interval || interval === 1) {
      return format(start, "MMMM yyyy");
    }
    // Multi-month (quarterly, semi-annual, etc.)
    if (start.getFullYear() === end.getFullYear()) {
      return `${format(start, "MMM")} – ${format(end, "MMM yyyy")}`;
    }
    return `${format(start, "MMM yyyy")} – ${format(end, "MMM yyyy")}`;
  }

  // Days-based
  if (start.getFullYear() === end.getFullYear()) {
    return `${format(start, "MMM d")} – ${format(end, "MMM d, yyyy")}`;
  }
  return `${format(start, "MMM d, yyyy")} – ${format(end, "MMM d, yyyy")}`;
}

/** Find the period in a list that contains a reference date (defaults to today). */
export function findCurrentPeriod(
  periods: BudgetPeriod[],
  referenceDate?: Date,
): BudgetPeriod | undefined {
  const ref = referenceDate ?? new Date();
  const refStr = format(ref, "yyyy-MM-dd");
  return periods.find((p) => p.periodStart <= refStr && p.periodEnd >= refStr);
}

/** Navigate to adjacent period in a list. Returns null if at boundary. */
export function getAdjacentPeriod(
  periods: BudgetPeriod[],
  currentStart: string,
  direction: -1 | 1,
): BudgetPeriod | null {
  const idx = periods.findIndex((p) => p.periodStart === currentStart);
  if (idx === -1) return null;
  const nextIdx = idx + direction;
  if (nextIdx < 0 || nextIdx >= periods.length) return null;
  return periods[nextIdx];
}
