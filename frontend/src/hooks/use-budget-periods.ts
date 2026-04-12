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
