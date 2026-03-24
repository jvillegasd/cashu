import { useQuery } from "@tanstack/react-query";
import { clientApi } from "@/lib/api-client";
import type { PeriodSummary, SpendingBreakdown, UpcomingPayment } from "@/types";

interface ExpenseGroupResponse {
  group: string;
  amount: number;
  percent_total: number;
}

interface SummaryResponse {
  income_earned: number;
  income_projected: number;
  income_remaining: number;
  expenses_recurring: number;
  expenses_other: number;
  current_net: number;
  projected_net: number;
  expenses_by_group: ExpenseGroupResponse[];
}

interface BreakdownItem {
  category: string;
  actual: number;
  budgeted: number;
  percent_total: number;
}

interface BreakdownResponse {
  income: BreakdownItem[];
  expenses: BreakdownItem[];
}

interface UpcomingResponse {
  id: number;
  name: string;
  date: string;
  amount: number;
  is_income: boolean;
  label: string | null;
}

export function usePeriodSummary(month?: string) {
  const params = month ? `?month=${month}` : "";
  return useQuery({
    queryKey: ["dashboard", "summary", month],
    queryFn: async (): Promise<PeriodSummary> => {
      const data = await clientApi.get<SummaryResponse>(`/dashboard/summary${params}`);
      return {
        incomeEarned: data.income_earned,
        incomeProjected: data.income_projected,
        incomeRemaining: data.income_remaining,
        expensesRecurring: data.expenses_recurring,
        expensesOther: data.expenses_other,
        currentNet: data.current_net,
        projectedNet: data.projected_net,
        expensesByGroup: (data.expenses_by_group || []).map((g) => ({
          group: g.group,
          amount: g.amount,
          percentTotal: g.percent_total,
        })),
      };
    },
  });
}

export function useSpendingBreakdown(month?: string) {
  const params = month ? `?month=${month}` : "";
  return useQuery({
    queryKey: ["dashboard", "breakdown", month],
    queryFn: async (): Promise<{ income: SpendingBreakdown[]; expenses: SpendingBreakdown[] }> => {
      const data = await clientApi.get<BreakdownResponse>(`/dashboard/breakdown${params}`);
      const mapItem = (item: BreakdownItem): SpendingBreakdown => ({
        category: item.category,
        actual: item.actual,
        budgeted: item.budgeted,
        percentTotal: item.percent_total,
      });
      return {
        income: data.income.map(mapItem),
        expenses: data.expenses.map(mapItem),
      };
    },
  });
}

export function useUpcomingPayments() {
  return useQuery({
    queryKey: ["dashboard", "upcoming"],
    queryFn: async (): Promise<UpcomingPayment[]> => {
      const data = await clientApi.get<UpcomingResponse[]>("/dashboard/upcoming");
      return data.map((item) => ({
        id: item.id,
        name: item.name,
        date: item.date,
        amount: item.amount,
        isIncome: item.is_income,
        label: item.label ?? "",
      }));
    },
  });
}
