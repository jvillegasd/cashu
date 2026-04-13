import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { BudgetPeriod } from "@/lib/period-utils";

/** Fetch all budget period boundaries for a given year. */
export function useBudgetPeriods(year: number) {
  return useQuery({
    queryKey: ["budgets", "periods", year],
    queryFn: async () => {
      const data = await apiClient.get<
        { period_start: string; period_end: string }[]
      >("/budgets/periods", { params: { year } });
      return data.map(
        (p): BudgetPeriod => ({
          periodStart: p.period_start,
          periodEnd: p.period_end,
        }),
      );
    },
    staleTime: 5 * 60_000,
  });
}

/** Fetch periods for a 3-year window (centerYear ± 1) and merge into a single
 *  deduplicated, sorted list. This ensures navigation across year boundaries
 *  works without gaps. */
export function useBudgetPeriodsWindow(centerYear: number) {
  const { data: prev } = useBudgetPeriods(centerYear - 1);
  const { data: curr } = useBudgetPeriods(centerYear);
  const { data: next } = useBudgetPeriods(centerYear + 1);

  return useMemo(() => {
    const all = [...(prev ?? []), ...(curr ?? []), ...(next ?? [])];
    // Deduplicate by periodStart (periods spanning year boundaries appear in both years)
    const seen = new Set<string>();
    const unique: BudgetPeriod[] = [];
    for (const p of all) {
      if (!seen.has(p.periodStart)) {
        seen.add(p.periodStart);
        unique.push(p);
      }
    }
    return unique.sort((a, b) => a.periodStart.localeCompare(b.periodStart));
  }, [prev, curr, next]);
}
